import { useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart,
  Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import "./widget.css";

// A pie with more slices than this is unreadable, so it is drawn as bars.
const MAX_SLICES = 5;

const number = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
const compact = new Intl.NumberFormat("en-US", { notation: "compact" });

const axis = {
  tick: { fill: "var(--text-secondary)", fontSize: 12 },
  stroke: "var(--grid)",
  tickLine: false,
};
const tooltip = {
  formatter: (value) => number.format(value),
  contentStyle: { background: "var(--surface)", border: "1px solid var(--grid)" },
  labelStyle: { color: "var(--text-primary)" },
  itemStyle: { color: "var(--text-primary)" },
};

function describeFilters({ region, category, start_date, end_date }) {
  return [
    region,
    category,
    start_date && `from ${start_date}`,
    end_date && `to ${end_date}`,
  ].filter(Boolean).join(" · ");
}

function DataTable({ rows, label, metric }) {
  return (
    <table>
      <thead>
        <tr><th>{label}</th><th>{metric}</th></tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.label}>
            <td>{row.label}</td>
            <td>{number.format(row.value)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Chart({ type, rows, metric }) {
  if (type === "line") {
    return (
      <LineChart data={rows}>
        <CartesianGrid stroke="var(--grid)" vertical={false} />
        <XAxis dataKey="label" {...axis} minTickGap={24} />
        <YAxis {...axis} axisLine={false} tickFormatter={compact.format} width={48} />
        <Tooltip {...tooltip} />
        <Line dataKey="value" name={metric} stroke="var(--series-1)" strokeWidth={2}
          dot={rows.length < 2} activeDot={{ r: 5 }} isAnimationActive={false} />
      </LineChart>
    );
  }

  if (type === "pie" && rows.length <= MAX_SLICES) {
    return (
      <PieChart>
        <Pie data={rows} dataKey="value" nameKey="label" innerRadius="50%" outerRadius="70%"
          stroke="var(--surface)" strokeWidth={2} isAnimationActive={false}
          label={({ percent }) => `${Math.round(percent * 100)}%`}>
          {rows.map((row, index) => (
            <Cell key={row.label} fill={`var(--series-${index + 1})`} />
          ))}
        </Pie>
        <Tooltip {...tooltip} />
        <Legend formatter={(value) => <span className="legend-text">{value}</span>} />
      </PieChart>
    );
  }

  return (
    <BarChart data={rows}>
      <CartesianGrid stroke="var(--grid)" vertical={false} />
      <XAxis dataKey="label" {...axis} />
      <YAxis {...axis} axisLine={false} tickFormatter={compact.format} width={48} />
      <Tooltip {...tooltip} cursor={{ fill: "var(--grid)", opacity: 0.4 }} />
      <Bar dataKey="value" name={metric} fill="var(--series-1)" maxBarSize={40}
        radius={[4, 4, 0, 0]} isAnimationActive={false} />
    </BarChart>
  );
}

export default function Widget({ widget }) {
  const [asTable, setAsTable] = useState(false);
  const { type, title, data, group_by } = widget;
  const metric = widget.metric.replaceAll("_", " ");
  const filters = describeFilters(widget);
  const empty = data.rows && data.rows.length === 0;

  let body;
  if (data.error) {
    body = <p className="notice">{data.error}</p>;
  } else if (type === "kpi") {
    body = <p className="kpi">{number.format(data.value)}</p>;
  } else if (empty) {
    body = <p className="notice">No data for this selection.</p>;
  } else if (type === "table" || asTable) {
    body = <DataTable rows={data.rows} label={group_by} metric={metric} />;
  } else {
    body = (
      <ResponsiveContainer width="100%" height={260}>
        {Chart({ type, rows: data.rows, metric })}
      </ResponsiveContainer>
    );
  }

  return (
    <article className={`card ${type}`}>
      <div className="card-head">
        <div>
          <h3>{title}</h3>
          <p>{[metric, group_by && `by ${group_by}`, filters].filter(Boolean).join(" · ")}</p>
        </div>
        {["bar", "line", "pie"].includes(type) && !data.error && !empty && (
          <button onClick={() => setAsTable(!asTable)}>{asTable ? "Chart" : "Table"}</button>
        )}
      </div>
      {body}
    </article>
  );
}
