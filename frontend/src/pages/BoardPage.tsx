import { useEffect, useState, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import api from "../api/axios";
import Column from "../components/board/Column";
import CardModal from "../components/board/CardModal";
import { DragDropContext, Droppable, Draggable } from "react-beautiful-dnd";
import type { DropResult } from "react-beautiful-dnd";

export default function BoardPage() {
  const { boardId } = useParams<{ boardId: string }>();
  const [columns, setColumns] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedCard, setSelectedCard] = useState<any | null>(null);

  const fetchColumns = useCallback(async () => {
    if (!boardId) return;
    setLoading(true);
    try {
      const res = await api.get(`/api/boards/${boardId}/columns`);
      const cols = res.data;
      const colsWithCards = await Promise.all(
        cols.map(async (c: any) => {
          const cards = (await api.get(`/api/columns/${c.id}/cards`)).data;
          cards.sort((a: any, b: any) => (a.order ?? 0) - (b.order ?? 0));
          return { ...c, cards };
        })
      );
      setColumns(colsWithCards);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [boardId]);

  useEffect(() => {
    fetchColumns();
  }, [fetchColumns]);

  // WebSocket
  useEffect(() => {
    if (!boardId) return;
    const token = localStorage.getItem("token");
    const ws = new WebSocket(`ws://127.0.0.1:8000/ws/boards/${boardId}?token=${token}`);

    ws.onopen = () => console.log("WS connected to board", boardId);

    ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data);
        if (!msg || !msg.type) return;

        switch (msg.type) {
          case "card_created":
            handleCardCreated(msg.payload);
            break;
          case "card_updated":
            handleCardUpdated(msg.payload);
            break;
          case "card_deleted":
            handleCardDeleted(msg.payload);
            break;
          case "column_created":
            handleColumnCreated(msg.payload);
            break;
          case "column_updated":
            handleColumnUpdated(msg.payload);
            break;
          case "column_deleted":
            handleColumnDeleted(msg.payload);
            break;
          case "attachment_added":
            handleAttachmentAdded(msg.payload);
            break;
          case "attachment_deleted":
            handleAttachmentDeleted(msg.payload);
            break;
          default:
            console.log("Unhandled WS message:", msg);
        }
      } catch (err) {
        console.error("WS parse error", err);
      }
    };

    ws.onerror = (e) => console.error("WS error", e);
    ws.onclose = (e) => console.log("WS closed", e);
    ws.onopen = () => console.log("WS readyState after open:", ws.readyState);

    return () => ws.close();
  }, [boardId]);

  const handleCardCreated = (card: any) => {
    setColumns((prev) => {
      return prev.map((col) => {
        if (col.id === card.column_id) {
          return { ...col, cards: [...col.cards, card] };
        }
        return col;
      });
    });
  };

  const handleCardUpdated = (payload: any) => {
    setColumns((prev) => {
      // If column changed, remove from old and add to new
      const cardId = payload.id;
      let found: any = null;
      let fromColId: number | null = null;

      const next = prev.map((col) => {
        const idx = col.cards.findIndex((c: any) => c.id === cardId);
        if (idx !== -1) {
          found = col.cards[idx];
          fromColId = col.id;
          const newCards = [...col.cards.slice(0, idx), ...col.cards.slice(idx + 1)];
          return { ...col, cards: newCards };
        }
        return col;
      });

      // Insert into destination column if provided
      return next.map((col) => {
        if (col.id === payload.column_id) {
          // place at provided order index or at end
          const insertIndex = payload.order ?? col.cards.length;
          const newCards = [...col.cards];
          newCards.splice(insertIndex, 0, { ...found, ...payload });
          return { ...col, cards: newCards };
        }
        // if same column and only updated content, update card in place
        if (col.id === fromColId && found && payload.column_id === fromColId) {
          return { ...col, cards: col.cards.map((c: any) => (c.id === cardId ? { ...c, ...payload } : c)) };
        }
        return col;
      });
    });
  };

  const handleCardDeleted = (payload: any) => {
    const cardId = payload.id;
    setColumns((prev) => prev.map((col) => ({ ...col, cards: col.cards.filter((c: any) => c.id !== cardId) })));
  };

  const handleColumnCreated = (col: any) => {
    setColumns((prev) => [...prev, { ...col, cards: [] }]);
  };

  const handleColumnUpdated = (col: any) => {
    setColumns((prev) => prev.map((c) => (c.id === col.id ? { ...c, ...col } : c)));
  };

  const handleColumnDeleted = (payload: any) => {
    const id = payload.id;
    setColumns((prev) => prev.filter((c) => c.id !== id));
  };

  const [attachmentsRefreshSignal, setAttachmentsRefreshSignal] = useState(0);

  const handleAttachmentAdded = (payload: any) => {
    if (selectedCard && selectedCard.id === payload.card_id) {
      setAttachmentsRefreshSignal((s) => s + 1);
    }
  };

  const handleAttachmentDeleted = (payload: any) => {
    if (selectedCard && selectedCard.id === payload.card_id) {
      setAttachmentsRefreshSignal((s) => s + 1);
    }
  };

  const onDragEnd = async (result: DropResult) => {
    console.debug("onDragEnd result:", result);
    if (!result.destination) return;

    const sourceColId = parseInt(result.source.droppableId);
    const destColId = parseInt(result.destination.droppableId);
    const sourceIndex = result.source.index;
    const destIndex = result.destination.index;
    const cardId = parseInt(result.draggableId);

    // Optimistic UI update
    setColumns((prev) => {
      const next = prev.map((col) => ({ ...col, cards: [...col.cards] }));

      const sourceCol = next.find((c) => c.id === sourceColId)!;
      const destCol = next.find((c) => c.id === destColId)!;

      const [moved] = sourceCol.cards.splice(sourceIndex, 1);
      destCol.cards.splice(destIndex, 0, moved);

      // Recalculate order indices
      next.forEach((col) => {
        col.cards = col.cards.map((c: any, idx: number) => ({ ...c, order: idx }));
      });

      return next;
    });

    // Send API update
    try {
      const res = await api.patch(`/api/cards/${cardId}`, {
        column_id: destColId,
        order: destIndex,
      });
      console.debug("card update response:", res.status, res.data);
      // Re-sync state from server to ensure consistency
      await fetchColumns();
    } catch (err) {
      console.error(err);
      // on error, refetch to revert optimistic change
      await fetchColumns();
    }
  };

  const openCard = (id: number) => {
    // find card in columns
    for (const col of columns) {
      const c = col.cards.find((x: any) => x.id === id);
      if (c) {
        setSelectedCard(c);
        return;
      }
    }
  };

  const onCardSaved = (card: any) => {
    // update card in state
    setColumns((prev) => prev.map((col) => ({ ...col, cards: col.cards.map((c: any) => (c.id === card.id ? { ...c, ...card } : c)) })));
  };

  return (
    <div style={{ padding: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Board {boardId}</h2>
        <div>
          <Link to="/boards" style={{ marginRight: 12 }}>← Back</Link>
        </div>
      </div>

      {loading && <p>Loading...</p>}

      <DragDropContext onDragEnd={onDragEnd}>
        <div style={{ display: "flex", alignItems: "flex-start", gap: 12, overflowX: "auto", paddingTop: 12 }}>
          {columns.map((col, idx) => (
            <Droppable droppableId={String(col.id)} key={col.id}>
              {(provided, snapshot) => {
                // Debug: log droppable props to help diagnose the isDropDisabled invariant
                console.debug('Droppable props for column', col.id, provided.droppableProps);

                // Normalize isDropDisabled to a boolean in case the library or environment
                // provides an undefined / non-boolean value (helps avoid the invariant).
                const normalizedDroppableProps: any = {
                  ...provided.droppableProps,
                  isDropDisabled: Boolean((provided.droppableProps as any)?.isDropDisabled),
                };

                return (
                  <div ref={provided.innerRef} {...normalizedDroppableProps}>
                    <div style={{ minWidth: 280 }}>
                      <h3>{col.title}</h3>
                      <div>
                        {col.cards.map((card: any, i: number) => (
                          <Draggable draggableId={String(card.id)} index={i} key={card.id}>
                            {(draggableProvided) => (
                              <div ref={draggableProvided.innerRef} {...draggableProvided.draggableProps} {...draggableProvided.dragHandleProps}>
                                <div style={{ marginBottom: 8 }} onClick={() => openCard(card.id)}>
                                  <div style={{ padding: 8, background: "#fff", borderRadius: 4 }}>{card.title}</div>
                                </div>
                              </div>
                            )}
                          </Draggable>
                        ))}
                        {provided.placeholder}
                      </div>
                    </div>
                  </div>
                );
              }}
            </Droppable>
          ))}
        </div>
      </DragDropContext>

      {selectedCard && (
        <CardModal card={selectedCard} onClose={() => setSelectedCard(null)} onSaved={onCardSaved} refreshSignal={attachmentsRefreshSignal} />
      )}
    </div>
  );
}
