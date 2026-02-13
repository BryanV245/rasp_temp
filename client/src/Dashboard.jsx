import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend
} from "recharts";

const API_BASE = import.meta.env.VITE_API_BASE;

export default function Dashboard() {
  const [data, setData] = useState([]);
  const [error, setError] = useState(null);

  async function fetchData() {
    try {
      const res = await fetch(`${API_BASE}/readings/latest?limit=100`);
      const json = await res.json();

      if (!res.ok || !json.ok) {
        throw new Error(json?.error || "API error");
      }

      setData(json.rows);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 3000);
    return () => clearInterval(interval);
  }, []);

  if (error) {
    return <div style={{ padding: 20 }}>Error: {error}</div>;
  }

  return (
    <div style={{ padding: 20 }}>
      <h2>Tempurature</h2>

      <div style={{ height: 200 }}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="created_at" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="temp_c" stroke="#ff7300" dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <h2>Humidity</h2>

      <div style={{ height: 200 }}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="created_at" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="humidity_pct" stroke="#387908" dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>

    
    

    
  );
}
