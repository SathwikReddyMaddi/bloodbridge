import React from 'react'
export default function Summary({ n }) {
  return (
    <article>
      <strong>{n.group}</strong>
      <div>
        <b>
          {n.hospital || n.city} · {n.component}
        </b>
        <p>
          {n.units ? n.units + " unit(s)" : n.distance + " km away"} ·{" "}
          {new Date(n.due).toLocaleString()}
        </p>
      </div>
      <em>{n.urgency}</em>
    </article>
  );
}

