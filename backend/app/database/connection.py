from sqlalchemy import JSON, Column, ForeignKey, Integer, String, create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from ..core.config import settings


class Base(DeclarativeBase):
    id = Column(Integer, primary_key=True)


class Repository(Base):
    __tablename__ = "repositories"
    source = Column(String, unique=True)
    head = Column(String)
    meta = Column(JSON)


class Revision(Base):
    __tablename__ = "revisions"
    repo = Column(ForeignKey("repositories.id", ondelete="CASCADE"))
    head = Column(String)
    manifest = Column(JSON)


class File(Base):
    __tablename__ = "files"
    repo = Column(ForeignKey("repositories.id", ondelete="CASCADE"))
    path = Column(String)
    digest = Column(String)
    body = Column(String)
    parsed = Column(JSON)


class Symbol(Base):
    __tablename__ = "symbols"
    repo = Column(ForeignKey("repositories.id", ondelete="CASCADE"))
    name = Column(String)
    info = Column(JSON)


class Dependency(Base):
    __tablename__ = "dependencies"
    repo = Column(ForeignKey("repositories.id", ondelete="CASCADE"))
    info = Column(JSON)


class Commit(Base):
    __tablename__ = "commits"
    repo = Column(ForeignKey("repositories.id", ondelete="CASCADE"))
    info = Column(JSON)


class Job(Base):
    __tablename__ = "jobs"
    status = Column(String)
    result = Column(JSON)
    kind = Column(String)


class Investigation(Base):
    __tablename__ = "investigations"
    repo = Column(ForeignKey("repositories.id", ondelete="CASCADE"))
    report = Column(JSON)


class Hypothesis(Base):
    __tablename__ = "hypotheses"
    investigation = Column(ForeignKey("investigations.id", ondelete="CASCADE"))
    finding = Column(JSON)


settings.data.mkdir(exist_ok=True, parents=True)
engine = create_engine(f"sqlite:///{settings.data}/detective.db", connect_args={"timeout": 20})


@event.listens_for(engine, "connect")
def configure(db, _):
    db.execute("pragma foreign_keys=on")
    db.execute("pragma journal_mode=wal")


Session = sessionmaker(engine, expire_on_commit=False)


def session():
    with Session() as db:
        yield db
