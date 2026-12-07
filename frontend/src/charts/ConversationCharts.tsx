import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const TOOLTIP_STYLE = {
  backgroundColor: "#0B1224",
  border: "1px solid rgba(148,163,184,0.25)",
  borderRadius: "12px",
  color: "#F8FAFC",
  fontSize: "12px",
};

const PALETTE = ["#7C5CFC", "#21B8FF", "#22C55E", "#F59E0B", "#EC4899", "#38BDF8"];
const SENTIMENT_COLORS: Record<string, string> = {
  Positive: "#22C55E",
  Neutral: "#21B8FF",
  Negative: "#EF4444",
};

function EmptyChart({ message = "No data available for current filter selection." }: { message?: string }) {
  return (
    <div className="h-[260px] flex items-center justify-center text-xs text-slate-500">
      {message}
    </div>
  );
}

// 1. Total messages by participant - Bar Chart
export function MessagesByParticipantBarChart({
  data,
}: {
  data: Array<{ participant: string; total_messages: number; total_words?: number }>;
}) {
  if (!data.length) return <EmptyChart />;
  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data.slice(0, 10)} margin={{ top: 10, right: 16, left: 0, bottom: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
          <XAxis dataKey="participant" stroke="#94A3B8" fontSize={11} />
          <YAxis stroke="#94A3B8" fontSize={11} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Bar dataKey="total_messages" name="Messages" fill="#7C5CFC" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// 2. Messages over time - Line Chart
export function MessagesOverTimeLineChart({
  data,
}: {
  data: Array<{ date: string; count: number }>;
}) {
  if (!data.length) return <EmptyChart message="No dated messages available." />;
  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
          <XAxis dataKey="date" stroke="#94A3B8" fontSize={11} />
          <YAxis stroke="#94A3B8" fontSize={11} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Line
            type="monotone"
            dataKey="count"
            name="Messages"
            stroke="#21B8FF"
            strokeWidth={2.5}
            dot={{ r: 3, fill: "#21B8FF" }}
            activeDot={{ r: 5 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

// 3. Hourly activity - Bar Chart
export function HourlyActivityBarChart({
  data,
}: {
  data: Array<{ hour: number; count: number }>;
}) {
  if (!data.some((d) => d.count > 0)) return <EmptyChart message="No hourly timestamps available." />;
  const formatted = data.map((d) => ({
    label: `${String(d.hour).padStart(2, "0")}:00`,
    count: d.count,
  }));
  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={formatted} margin={{ top: 10, right: 16, left: 0, bottom: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
          <XAxis dataKey="label" stroke="#94A3B8" fontSize={10} interval={2} />
          <YAxis stroke="#94A3B8" fontSize={11} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Bar dataKey="count" name="Messages" fill="#21B8FF" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// 4. Weekly activity - 7x24 Heatmap
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export function WeeklyActivityHeatmap({
  data,
}: {
  data: Array<{ day: string; hour: number; count: number }>;
}) {
  if (!data.length) return <EmptyChart message="No timestamped heatmap data available." />;

  const maxCount = Math.max(1, ...data.map((d) => d.count));
  const lookup = new Map<string, number>();
  for (const item of data) {
    lookup.set(`${item.day}-${item.hour}`, item.count);
  }

  return (
    <div className="overflow-x-auto">
      <div className="min-w-[640px] space-y-1.5">
        <div className="grid grid-cols-[80px_repeat(24,minmax(0,1fr))] gap-1 text-[10px] text-slate-500">
          <div />
          {Array.from({ length: 24 }, (_, h) => (
            <div key={h} className="text-center">
              {h % 3 === 0 ? h : ""}
            </div>
          ))}
        </div>
        {WEEKDAYS.map((day) => (
          <div
            key={day}
            className="grid grid-cols-[80px_repeat(24,minmax(0,1fr))] gap-1 items-center"
          >
            <span className="text-xs text-slate-400 truncate pr-2">{day.slice(0, 3)}</span>
            {Array.from({ length: 24 }, (_, hour) => {
              const count = lookup.get(`${day}-${hour}`) ?? 0;
              const intensity = count === 0 ? 0 : Math.max(0.2, count / maxCount);
              return (
                <div
                  key={hour}
                  title={`${day} ${String(hour).padStart(2, "0")}:00 — ${count} messages`}
                  className="h-5 rounded transition-transform hover:scale-110 border border-slate-800/50"
                  style={{
                    backgroundColor:
                      count === 0
                        ? "rgba(15, 23, 42, 0.7)"
                        : `rgba(124, 92, 252, ${intensity.toFixed(2)})`,
                  }}
                />
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
}

// 5. Sentiment distribution - Donut Chart
export function SentimentDonutChart({
  data,
}: {
  data: Array<{ sentiment: string; count: number; percentage: number }>;
}) {
  if (!data.some((d) => d.count > 0)) return <EmptyChart />;
  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            dataKey="count"
            nameKey="sentiment"
            cx="50%"
            cy="50%"
            innerRadius={62}
            outerRadius={95}
            paddingAngle={3}
          >
            {data.map((entry) => (
              <Cell
                key={entry.sentiment}
                fill={SENTIMENT_COLORS[entry.sentiment] ?? "#7C5CFC"}
              />
            ))}
          </Pie>
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

// 6. Sentiment over time - Area Chart
export function SentimentOverTimeAreaChart({
  data,
}: {
  data: Array<{ date: string; positive: number; neutral: number; negative: number }>;
}) {
  if (!data.length) return <EmptyChart message="No dated sentiment series available." />;
  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
          <XAxis dataKey="date" stroke="#94A3B8" fontSize={11} />
          <YAxis stroke="#94A3B8" fontSize={11} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Area
            type="monotone"
            dataKey="positive"
            name="Positive"
            stackId="1"
            stroke="#22C55E"
            fill="#22C55E"
            fillOpacity={0.35}
          />
          <Area
            type="monotone"
            dataKey="neutral"
            name="Neutral"
            stackId="1"
            stroke="#21B8FF"
            fill="#21B8FF"
            fillOpacity={0.28}
          />
          <Area
            type="monotone"
            dataKey="negative"
            name="Negative"
            stackId="1"
            stroke="#EF4444"
            fill="#EF4444"
            fillOpacity={0.35}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

// 7. Top emojis - Bar Chart
export function TopEmojisBarChart({
  data,
}: {
  data: Array<{ emoji: string; count: number }>;
}) {
  if (!data.length) return <EmptyChart message="No emojis found in selected messages." />;
  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data.slice(0, 12)} margin={{ top: 10, right: 16, left: 0, bottom: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
          <XAxis dataKey="emoji" stroke="#F8FAFC" fontSize={16} />
          <YAxis stroke="#94A3B8" fontSize={11} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Bar dataKey="count" name="Count" fill="#F59E0B" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// 9. Response time comparison - Bar Chart
export function ResponseTimeComparisonBarChart({
  data,
}: {
  data: Array<{
    participant: string;
    average_response_seconds: number | null;
    median_response_seconds: number | null;
  }>;
}) {
  const valid = data.filter((d) => d.average_response_seconds !== null);
  if (!valid.length) return <EmptyChart message="Not enough cross-participant replies within window." />;

  const chartData = valid.map((d) => ({
    participant: d.participant,
    avgMinutes: Number(((d.average_response_seconds ?? 0) / 60).toFixed(2)),
    medianMinutes: Number(((d.median_response_seconds ?? 0) / 60).toFixed(2)),
  }));

  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartData} margin={{ top: 10, right: 16, left: 0, bottom: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
          <XAxis dataKey="participant" stroke="#94A3B8" fontSize={11} />
          <YAxis stroke="#94A3B8" fontSize={11} unit="m" />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Bar dataKey="avgMinutes" name="Avg Reply (min)" fill="#7C5CFC" radius={[6, 6, 0, 0]} />
          <Bar dataKey="medianMinutes" name="Median Reply (min)" fill="#21B8FF" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// 10. Participant activity comparison - Radar Chart
export function ParticipantRadarChart({
  participants,
}: {
  participants: Array<{
    participant: string;
    total_messages: number;
    total_words: number;
    question_count: number;
    emoji_count: number;
    conversations_started: number;
  }>;
}) {
  const top = participants.slice(0, 4);
  if (!top.length) return <EmptyChart />;

  const maxMsgs = Math.max(1, ...top.map((p) => p.total_messages));
  const maxWords = Math.max(1, ...top.map((p) => p.total_words));
  const maxQuestions = Math.max(1, ...top.map((p) => p.question_count));
  const maxEmojis = Math.max(1, ...top.map((p) => p.emoji_count));
  const maxStarts = Math.max(1, ...top.map((p) => p.conversations_started));

  const dimensions = [
    { metric: "Messages", getter: (p: (typeof top)[0]) => Math.round((p.total_messages / maxMsgs) * 100) },
    { metric: "Words", getter: (p: (typeof top)[0]) => Math.round((p.total_words / maxWords) * 100) },
    { metric: "Questions", getter: (p: (typeof top)[0]) => Math.round((p.question_count / maxQuestions) * 100) },
    { metric: "Emojis", getter: (p: (typeof top)[0]) => Math.round((p.emoji_count / maxEmojis) * 100) },
    { metric: "Initiations", getter: (p: (typeof top)[0]) => Math.round((p.conversations_started / maxStarts) * 100) },
  ];

  const radarData = dimensions.map((dim) => {
    const row: Record<string, string | number> = { metric: dim.metric };
    for (const p of top) {
      row[p.participant] = dim.getter(p);
    }
    return row;
  });

  return (
    <div className="h-[290px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={radarData}>
          <PolarGrid stroke="rgba(148,163,184,0.2)" />
          <PolarAngleAxis dataKey="metric" stroke="#94A3B8" fontSize={11} />
          <PolarRadiusAxis domain={[0, 100]} stroke="#475569" fontSize={10} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          {top.map((p, idx) => (
            <Radar
              key={p.participant}
              name={p.participant}
              dataKey={p.participant}
              stroke={PALETTE[idx % PALETTE.length]}
              fill={PALETTE[idx % PALETTE.length]}
              fillOpacity={0.22}
            />
          ))}
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
