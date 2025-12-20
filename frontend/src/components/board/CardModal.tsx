import React, { useEffect, useState } from "react";
import api from "../../api/axios";

type Props = {
  card: any | null;
  onClose: () => void;
  onSaved: (card: any) => void;
  refreshSignal?: number;
};

export default function CardModal({ card, onClose, onSaved, refreshSignal }: Props) {
  const [loading, setLoading] = useState(false);
  const [localCard, setLocalCard] = useState<any | null>(card);
  const [attachments, setAttachments] = useState<any[]>([]);
  const [file, setFile] = useState<File | null>(null);

  useEffect(() => {
    setLocalCard(card);
    if (!card) return;
    api.get(`/api/cards/${card.id}/attachments`)
      .then((res) => setAttachments(res.data))
      .catch(console.error);
  }, [card]);

  useEffect(() => {
    // When refreshSignal changes, re-fetch attachments for currently open card
    if (!card) return;
    api.get(`/api/cards/${card.id}/attachments`)
      .then((res) => setAttachments(res.data))
      .catch(console.error);
  }, [refreshSignal, card?.id]);

  if (!card) return null;

  const save = async () => {
    if (!localCard) return;
    setLoading(true);
    try {
      const res = await api.patch(`/api/cards/${localCard.id}`, {
        title: localCard.title,
        description: localCard.description,
      });
      onSaved(res.data);
      onClose();
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const upload = async () => {
    if (!file || !card) return;
    const form = new FormData();
    form.append("file", file);
    await api.post(`/api/cards/${card.id}/attachments`, form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    const res = await api.get(`/api/cards/${card.id}/attachments`);
    setAttachments(res.data);
    setFile(null);
  };

  return (
    <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.4)", display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ width: 600, background: "white", padding: 20, borderRadius: 6 }}>
        <h3>Card #{card.id}</h3>
        {loading && <p>Loading...</p>}
        {localCard && (
          <div>
            <div>
              <label>Title</label>
              <input value={localCard.title} onChange={(e) => setLocalCard({ ...localCard, title: e.target.value })} />
            </div>
            <div>
              <label>Description</label>
              <textarea value={localCard.description || ""} onChange={(e) => setLocalCard({ ...localCard, description: e.target.value })} />
            </div>

            <div style={{ marginTop: 10 }}>
              <h4>Attachments</h4>
              <ul>
                {attachments.map((a) => (
                  <li key={a.id}><a href={`/api/attachments/${a.id}`} target="_blank" rel="noreferrer">{a.filename}</a></li>
                ))}
              </ul>
              <input type="file" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
              <button onClick={upload} disabled={!file}>Upload</button>
            </div>

            <div style={{ marginTop: 10 }}>
              <button onClick={save} disabled={loading}>Save</button>
              <button onClick={onClose} style={{ marginLeft: 10 }}>Close</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
