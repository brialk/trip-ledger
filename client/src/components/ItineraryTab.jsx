import { useState } from "react";
import { api } from "../api.js";
import { useLoad } from "../hooks.js";
import { formatDay, titleCase } from "../utils.js";
import ConfirmButton from "./ConfirmButton.jsx";
import ItemForm from "./ItemForm.jsx";
import { Empty, ErrorMessage, Loading } from "./StatusMessage.jsx";

export default function ItineraryTab({ trip }) {
  const base = `/trips/${trip.id}/items`;
  const { data: items, error, loading, reload } = useLoad(() => api.get(base), [trip.id]);
  const [adding, setAdding] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [actionError, setActionError] = useState("");
  const [dragId, setDragId] = useState(null); // the item being dragged

  async function run(fn) {
    setActionError("");
    try {
      await fn();
      reload();
    } catch (err) {
      setActionError(err.message);
    }
  }

  // Save a new order for ONE day (the server needs every item id from that day)
  function saveOrder(dayItems) {
    run(() => api.put(`${base}/order`, { item_ids: dayItems.map((i) => i.id) }));
  }

  function move(dayItems, from, to) {
    if (to < 0 || to >= dayItems.length || from === to) return;
    const next = [...dayItems];
    const [moved] = next.splice(from, 1);
    next.splice(to, 0, moved);
    saveOrder(next);
  }

  // Earliest time first; items without a time go last
  function sortByTime(dayItems) {
    const sorted = [...dayItems].sort((a, b) => {
      if (!a.start_time && !b.start_time) return 0;
      if (!a.start_time) return 1;
      if (!b.start_time) return -1;
      return a.start_time.localeCompare(b.start_time);
    });
    saveOrder(sorted);
  }

  // Group the (already sorted) items by day
  const days = [];
  for (const item of items ?? []) {
    const last = days[days.length - 1];
    if (last && last.date === item.item_date) last.items.push(item);
    else days.push({ date: item.item_date, items: [item] });
  }

  return (
    <section>
      <div className="row between">
        <h2>Itinerary</h2>
        <div className="row">
          <span className="muted small-text">Drag <span aria-hidden="true">⠿</span> or use the arrows to reorder a day</span>
          {!adding && <button className="btn small primary" onClick={() => setAdding(true)}>+ Add activity</button>}
        </div>
      </div>

      {adding && (
        <ItemForm trip={trip} onCancel={() => setAdding(false)}
          onSubmit={async (f) => { await api.post(base, f); setAdding(false); reload(); }} />
      )}
      <ErrorMessage message={actionError} />
      {loading && !items && <Loading />}
      <ErrorMessage message={error} onRetry={reload} />
      {items && items.length === 0 && !adding && <Empty>Nothing planned yet. Add your first activity.</Empty>}

      {days.map((day) => (
        <div key={day.date} className="day">
          <div className="row between">
            <h3>{formatDay(day.date)}</h3>
            {day.items.length > 1 && (
              <button className="btn small" onClick={() => sortByTime(day.items)}>Sort by time</button>
            )}
          </div>
          {day.items.map((item, index) =>
            editingId === item.id ? (
              <ItemForm key={item.id} trip={trip} initial={item} onCancel={() => setEditingId(null)}
                onSubmit={async (f) => { await api.patch(`${base}/${item.id}`, f); setEditingId(null); reload(); }} />
            ) : (
              <div
                key={item.id}
                className={`card item${dragId === item.id ? " dragging" : ""}`}
                data-testid="itinerary-item"
                draggable
                onDragStart={(e) => {
                  setDragId(item.id);
                  e.dataTransfer.effectAllowed = "move";
                  e.dataTransfer.setData("text/plain", String(item.id));
                }}
                onDragEnd={() => setDragId(null)}
                onDragOver={(e) => {
                  // only allow dropping on items from the SAME day
                  if (day.items.some((i) => i.id === dragId)) e.preventDefault();
                }}
                onDrop={(e) => {
                  e.preventDefault();
                  const from = day.items.findIndex((i) => i.id === dragId);
                  setDragId(null);
                  if (from >= 0) move(day.items, from, index);
                }}
              >
                <span className="grip" aria-hidden="true" title="Drag to reorder">⠿</span>
                <div className="item-main">
                  <strong>{item.start_time && <span className="time">{item.start_time}</span>}{item.title}</strong>
                  <div className="muted small-text">
                    <span className="badge">{titleCase(item.category)}</span>{" "}
                    {item.location && <>{item.location} · </>}
                    {item.notes}
                  </div>
                </div>
                <div className="row">
                  <button className="btn small" aria-label={`Move ${item.title} up`} disabled={index === 0}
                    onClick={() => move(day.items, index, index - 1)}>↑</button>
                  <button className="btn small" aria-label={`Move ${item.title} down`} disabled={index === day.items.length - 1}
                    onClick={() => move(day.items, index, index + 1)}>↓</button>
                  <label className="check small-text">
                    <input type="checkbox" checked={item.booked}
                      onChange={(e) => run(() => api.patch(`${base}/${item.id}`, { booked: e.target.checked }))} />
                    Booked
                  </label>
                  <button className="btn small" onClick={() => setEditingId(item.id)}>Edit</button>
                  <ConfirmButton label={`Delete ${item.title}`} onConfirm={() => run(() => api.del(`${base}/${item.id}`))} />
                </div>
              </div>
            )
          )}
        </div>
      ))}
    </section>
  );
}
