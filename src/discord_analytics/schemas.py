"""Pydantic response models for the dashboard API."""

from pydantic import BaseModel


class DailyCount(BaseModel):
    date: str
    count: int


class UserCount(BaseModel):
    user_id: str
    name: str
    count: int


class ChannelCount(BaseModel):
    channel_id: str
    name: str
    count: int


class HeatmapCell(BaseModel):
    weekday: int
    hour: int
    count: int


class Totals(BaseModel):
    messages: int
    active_users: int
    active_channels: int


class Overview(BaseModel):
    days: int
    total_messages: int
    active_users: int
    active_channels: int
    avg_length: float
    previous: Totals
    daily: list[DailyCount]
    previous_daily: list[DailyCount]
    top_users: list[UserCount]
    top_channels: list[ChannelCount]
    hourly: list[HeatmapCell]


class Collaboration(BaseModel):
    collaborators: int
    replies_sent: int
    replies_received: int
    mentions_sent: int
    mentions_received: int
    reciprocity: float
    betweenness: float


class Evidence(BaseModel):
    message_id: str
    channel_name: str
    created_at: int
    snippet: str


class Score(BaseModel):
    variable: str
    score: int
    rationale: str
    window_start: int
    window_end: int
    model: str
    evidence: list[Evidence]


class MemberDetail(BaseModel):
    user_id: str
    name: str
    total_messages: int
    daily: list[DailyCount]
    channels: list[ChannelCount]
    collaboration: Collaboration
    scores: list[Score]


class NetworkNode(BaseModel):
    id: str
    name: str
    messages: int
    collaborators: int
    betweenness: float


class NetworkEdge(BaseModel):
    source: str
    target: str
    weight: int
    replies: int
    mentions: int


class ScorePoint(BaseModel):
    variable: str
    score: int
    window_start: int
    window_end: int
    model: str


class Network(BaseModel):
    days: int
    nodes: list[NetworkNode]
    edges: list[NetworkEdge]


class EvalHealth(BaseModel):
    model: str | None = None
    prompt_hash: str | None = None
    scores: int = 0
    users: int = 0
    last_run: int | None = None
