from sqlalchemy import Column, Integer, Float, String, DateTime
from sqlalchemy.sql import func

from app.database.session import Base


class BenchmarkResult(Base):
    __tablename__ = "benchmark_results"

    id = Column(Integer, primary_key=True, index=True)

    framework = Column(String(20), nullable=False)

    dataset = Column(String(50), nullable=False)

    response_time = Column(Float)

    throughput = Column(Float)

    cpu_usage = Column(Float)

    memory_usage = Column(Float)

    startup_time = Column(Float)

    solver_time = Column(Float)

    created_at = Column(DateTime(timezone=True), server_default=func.now())