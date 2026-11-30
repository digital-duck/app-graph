# Physics Simulator

A reactive position-to-velocity simulator that wires a position slider to a velocity graph through a pub/sub event model. No web framework or GUI toolkit is required — the library is pure Python and can run headless in tests or embedded in any application.

## Prerequisites

- Python 3.11+
- Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

```python
from app.position_slider import PositionSlider
from app.calculator import VelocityCalculator
from app.velocity_graph import VelocityGraph
from app.audit_logger import AuditLogger

calculator = VelocityCalculator()
graph = VelocityGraph(calculator, dt=1.0)
logger = AuditLogger()

slider = PositionSlider()
slider.subscribe(graph.redraw_curve)
slider.subscribe(logger.log_position_change)

slider.set_position(0.0)
slider.set_position(5.0)
slider.set_position(12.0)

print(graph.history)   # [(datetime, velocity), ...]
print(logger.log)      # [PositionUpdate(...), ...]
```

## Running Tests

```bash
pytest tests/
```

## API

| Class | Role |
|---|---|
| `PositionSlider` | Emits `PositionUpdate` events to all subscribers whenever `set_position` is called |
| `VelocityCalculator` | Computes instantaneous velocity from successive position samples and a time delta |
| `VelocityGraph` | Subscribes to position events and accumulates a timestamped velocity history |
| `AuditLogger` | Subscribes to position events and records every `PositionUpdate` for auditing |