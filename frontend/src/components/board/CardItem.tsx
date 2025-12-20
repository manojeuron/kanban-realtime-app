import React from "react";

export default function CardItem({ card, onClick }: { card: any; onClick: (id: number) => void }) {
  return (
    <div style={{ padding: 8, background: "#fff", borderRadius: 4, marginBottom: 8, boxShadow: "0 1px 0 rgba(9,30,66,.25)" }} onClick={() => onClick(card.id)}>
      <div style={{ fontWeight: 600 }}>{card.title}</div>
      <div style={{ color: "#666", fontSize: 12 }}>{card.description}</div>
    </div>
  );
}
