import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import { Empty, ErrorMessage, Loading } from "../components/StatusMessage.jsx";
import { useLoad } from "../hooks.js";
import { formatDate, formatDay, titleCase } from "../utils.js";

// PUBLIC page: anyone with the link can read the itinerary. No login, no editing.
export default function SharedTrip() {
  const { token } = useParams();
  const { data, error, loading, reload } = useLoad(() => api.get(`/shared/${token}`), [token]);

  if (loading && !data) return <Loading />;
  if (error) {
    return (
      <main className="narrow">
        <ErrorMessage message={error} onRetry={reload} />
        <p className="center"><Link to="/login">TripLedger home</Link></p>
      </main>
    );
  }

  const { trip, items } = data;
  const days = [];
  for (const item of items) {
    const last = days[days.length - 1];
    if (last && last.date === item.item_date) last.items.push(item);
    else days.push({ date: item.item_date, items: [item] });
  }

  return (
    <main>
      <p><span className="badge soon">Read-only shared itinerary</span></p>
      <h1>{trip.title}</h1>
      <p className="muted">{trip.destination} · {formatDate(trip.start_date)} - {formatDate(trip.end_date)}</p>
      {trip.notes && <p>{trip.notes}</p>}
      {items.length === 0 && <Empty>No activities have been added yet.</Empty>}
      {days.map((day) => (
        <div key={day.date} className="day">
          <h3>{formatDay(day.date)}</h3>
          {day.items.map((item, i) => (
            <div key={i} className="card item">
              <div className="item-main">
                <strong>{item.start_time && <span className="time">{item.start_time}</span>}{item.title}</strong>
                <div className="muted small-text">
                  <span className="badge">{titleCase(item.category)}</span>{" "}
                  {item.location && <>{item.location} · </>}
                  {item.booked && <>Booked · </>}
                  {item.notes}
                </div>
              </div>
            </div>
          ))}
        </div>
      ))}
    </main>
  );
}
