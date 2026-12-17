/** Response shapes of the JSON API. They mirror src/discord_analytics/schemas.py. */

export interface DailyCount { date: string; count: number }
export interface UserCount { user_id: string; name: string; count: number }
export interface ChannelCount { channel_id: string; name: string; count: number }
export interface HeatmapCell { weekday: number; hour: number; count: number }
export interface Totals { messages: number; active_users: number; active_channels: number }

export interface Overview {
  days: number
  total_messages: number
  active_users: number
  active_channels: number
  avg_length: number
  previous: Totals
  daily: DailyCount[]
  previous_daily: DailyCount[]
  top_users: UserCount[]
  top_channels: ChannelCount[]
  hourly: HeatmapCell[]
}

export interface Collaboration {
  collaborators: number
  replies_sent: number
  replies_received: number
  mentions_sent: number
  mentions_received: number
  reciprocity: number
  betweenness: number
}

export interface Evidence {
  message_id: string
  channel_name: string
  created_at: number
  snippet: string
}

export interface Score {
  variable: string
  score: number
  rationale: string
  window_start: number
  window_end: number
  model: string
  evidence: Evidence[]
}

export interface MemberDetail {
  user_id: string
  name: string
  total_messages: number
  daily: DailyCount[]
  channels: ChannelCount[]
  collaboration: Collaboration
  scores: Score[]
}

export interface ScorePoint {
  variable: string
  score: number
  window_start: number
  window_end: number
  model: string
}

export interface NetworkNode {
  id: string
  name: string
  messages: number
  collaborators: number
  betweenness: number
}

export interface NetworkEdge {
  source: string
  target: string
  weight: number
  replies: number
  mentions: number
}

export interface Network { days: number; nodes: NetworkNode[]; edges: NetworkEdge[] }

export interface EvalHealth {
  model: string | null
  prompt_hash: string | null
  scores: number
  users: number
  last_run: number | null
}

/** One line in a LineChart. The right axis runs from 1 to 5, for scores. */
export interface ChartSeries {
  label: string
  data: (number | null)[]
  color?: string
  dashed?: boolean
  fill?: boolean
  axis?: 'right'
}
