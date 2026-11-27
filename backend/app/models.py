"""股东会议案表决应用的持久化模型（全部为虚构演示数据）。"""

from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PersonRole(str, enum.Enum):
    shareholder = "shareholder"
    proxy = "proxy"
    secretary = "secretary"
    auditor = "auditor"


class ProposalStatus(str, enum.Enum):
    open = "open"          # 投票进行中
    sealed = "sealed"      # 截止封存，不可回写


class DelegationStatus(str, enum.Enum):
    pending = "pending"      # 已起草，待股东确认
    confirmed = "confirmed"  # 股东确认，当前有效
    revoked = "revoked"      # 股东已撤回


class CredentialStatus(str, enum.Enum):
    issued = "issued"
    voided = "voided"


class BallotChoice(str, enum.Enum):
    FOR = "for"
    AGAINST = "against"
    ABSTAIN = "abstain"


class VoteMode(str, enum.Enum):
    credential = "credential"  # 预签份额投票凭据
    online = "online"          # 在线核验当前有效委托关系


class VoteStatus(str, enum.Enum):
    active = "active"                # 当前有效
    withdrawn = "withdrawn"          # 因委托撤回而退出有效集合
    late_rejected = "late_rejected"  # 截止后晚到，未进入有效集合


class ReviewStatus(str, enum.Enum):
    open = "open"
    resolved = "resolved"


class Person(Base):
    __tablename__ = "persons"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(64))
    role: Mapped[PersonRole] = mapped_column(Enum(PersonRole, name="person_role"))
    # 演示登录口令（明文仅用于虚构模拟，不代表真实认证方案）
    demo_password: Mapped[str] = mapped_column(String(64), default="demo123")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RegisterEntry(Base):
    """登记日固定的有权份额；登记日后交易不改变本次额度。"""

    __tablename__ = "register_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), unique=True)
    share_class: Mapped[str] = mapped_column(String(16), default="ordinary")
    shares: Mapped[int] = mapped_column(Integer, CheckConstraint("shares >= 0"))
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    person: Mapped[Person] = relationship()


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(Text, default="")
    # 有权类别（虚构章程：只允许 ordinary 类别，另以 R2 演示限制）
    eligible_classes: Mapped[str] = mapped_column(String(128), default="ordinary")
    # 虚构通过标准：赞成严格超过参与有权票的一半
    pass_rule: Mapped[str] = mapped_column(String(128), default="for_gt_half_of_participating")
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[ProposalStatus] = mapped_column(
        Enum(ProposalStatus, name="proposal_status"), default=ProposalStatus.open
    )
    sealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RecusalEntry(Base):
    """议案回避名单（按份额回避），带版本号；秘书可在截止前调整。"""

    __tablename__ = "recusal_entries"
    __table_args__ = (UniqueConstraint("proposal_id", "person_id", name="uq_recusal_proposal_person"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"))
    shares: Mapped[int] = mapped_column(Integer, CheckConstraint("shares >= 0"))
    reason: Mapped[str] = mapped_column(String(255), default="关联交易回避（虚构）")
    version: Mapped[int] = mapped_column(Integer, default=1)
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    person: Mapped[Person] = relationship()


class RecusalChangeLog(Base):
    __tablename__ = "recusal_change_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    old_version: Mapped[int] = mapped_column(Integer)
    new_version: Mapped[int] = mapped_column(Integer)
    change_json: Mapped[str] = mapped_column(Text)
    changed_by: Mapped[int] = mapped_column(ForeignKey("persons.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Attendance(Base):
    """秘书核准的出席范围；未出席份额不伪作弃权，也不进分母。"""

    __tablename__ = "attendances"
    __table_args__ = (UniqueConstraint("proposal_id", "person_id", name="uq_attendance_proposal_person"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"))
    approved_by: Mapped[int] = mapped_column(ForeignKey("persons.id"))
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Delegation(Base):
    """按议案、按份额的部分委托；不可转委托，不可跨议案拼接。"""

    __tablename__ = "delegations"
    __table_args__ = (
        UniqueConstraint("proposal_id", "shareholder_id", "proxy_id", name="uq_delegation_triple"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    shareholder_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), index=True)
    proxy_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), index=True)
    shares: Mapped[int] = mapped_column(Integer, CheckConstraint("shares > 0"))
    status: Mapped[DelegationStatus] = mapped_column(
        Enum(DelegationStatus, name="delegation_status"), default=DelegationStatus.pending
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    shareholder: Mapped[Person] = relationship(foreign_keys=[shareholder_id])
    proxy: Mapped[Person] = relationship(foreign_keys=[proxy_id])


class VoteCredential(Base):
    """预签份额投票凭据：按议案把可用份额拆成持票人可控的令牌。"""

    __tablename__ = "vote_credentials"

    id: Mapped[int] = mapped_column(primary_key=True)
    token: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    shareholder_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), index=True)
    holder_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), comment="持票人：股东本人或代理人")
    shares: Mapped[int] = mapped_column(Integer, CheckConstraint("shares > 0"))
    status: Mapped[CredentialStatus] = mapped_column(
        Enum(CredentialStatus, name="credential_status"), default=CredentialStatus.issued
    )
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    void_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Ballot(Base):
    """一次投票提交；凭据票与在线票统一落表，旧票保留并标记退出原因。"""

    __tablename__ = "ballots"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    shareholder_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), index=True, comment="份额归属股东")
    voter_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), index=True, comment="实际投票人")
    credential_id: Mapped[int | None] = mapped_column(
        ForeignKey("vote_credentials.id"), unique=True, nullable=True
    )
    delegation_id: Mapped[int | None] = mapped_column(ForeignKey("delegations.id"), nullable=True)
    mode: Mapped[VoteMode] = mapped_column(Enum(VoteMode, name="vote_mode"))
    choice: Mapped[BallotChoice] = mapped_column(Enum(BallotChoice, name="ballot_choice"))
    shares: Mapped[int] = mapped_column(Integer, CheckConstraint("shares > 0"))
    status: Mapped[VoteStatus] = mapped_column(
        Enum(VoteStatus, name="vote_status"), default=VoteStatus.active, index=True
    )
    rejected_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VoteLedger(Base):
    """每股（归属股东维度）在每议案的当前有效占用，唯一约束兜底防双花。"""

    __tablename__ = "vote_ledger"
    __table_args__ = (
        UniqueConstraint("proposal_id", "voter_id", "shareholder_id", name="uq_ledger_triple"),
        CheckConstraint("used_shares >= 0", name="ck_ledger_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    voter_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), comment="占用方：本人或代理人")
    shareholder_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), comment="份额归属股东")
    used_shares: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class TallyVersion(Base):
    """计票版本：每次有效集合变化或封存都留一版快照。"""

    __tablename__ = "tally_versions"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    trigger: Mapped[str] = mapped_column(String(64))
    snapshot_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (UniqueConstraint("proposal_id", "version", name="uq_tally_proposal_version"),)


class ReviewCase(Base):
    """截止后的复核案件：只能记录与答复，不能回写封存结果。"""

    __tablename__ = "review_cases"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id"), index=True)
    requester_id: Mapped[int] = mapped_column(ForeignKey("persons.id"))
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(Text)
    status: Mapped[ReviewStatus] = mapped_column(
        Enum(ReviewStatus, name="review_status"), default=ReviewStatus.open
    )
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HandlingNote(Base):
    """每方可见的办理说明；recipient 为空表示全场可见。"""

    __tablename__ = "handling_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int | None] = mapped_column(ForeignKey("proposals.id"), nullable=True, index=True)
    recipient_id: Mapped[int | None] = mapped_column(ForeignKey("persons.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DenialEvent(Base):
    """每次被拒都留痕：接口、载荷、原因代码与明细。"""

    __tablename__ = "denial_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    proposal_id: Mapped[int | None] = mapped_column(ForeignKey("proposals.id"), nullable=True, index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("persons.id"), nullable=True)
    endpoint: Mapped[str] = mapped_column(String(128))
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    reason_code: Mapped[str] = mapped_column(String(64), index=True)
    reason_detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
