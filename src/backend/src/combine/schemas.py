from datetime import datetime

from src.schemas import ORMModel


class CombineResultRead(ORMModel):
    nfl_id: int
    draft_year: int
    combine_position: str
    combine_height: float
    combine_weight: int
    hand_size: float
    arm_length: float
    wing_span: float
    ten_yd_split: float | None
    forty: float | None
    vertical: float | None
    broad_jump: int | None
    three_cone: float | None
    short_shuttle: float | None
    bench_reps: int | None
    ngs_athleticism_score: int
    ngs_college_production_score: int | None
    ngs_final_score: int | None


class CombineTrackingRead(ORMModel):
    nfl_id: int
    event_id: str
    entity_type: str
    time: datetime
    draft_year: int
    drill_type: str
    drill_name: str
    attempt: int
    x: float
    y: float
    s: float
    a: float
    dis: float
    dir: float
