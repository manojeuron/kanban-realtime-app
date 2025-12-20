import React from "react";
import CardItem from "./CardItem";

export default function Column({ column, openCard }: { column: any; openCard: (id: number) => void }) {
  return (
    <div style={{ minWidth: 260, background: "#f4f5f7", padding: 10, borderRadius: 6, marginRight: 12 }}>
      <h4>{column.title}</h4>
      <div>
        {column.cards.map((c: any) => (
          <CardItem key={c.id} card={c} onClick={openCard} />
        ))}
      </div>
    </div>
  );
}
