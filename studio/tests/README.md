# Studio

## Running Metrics Tests

```bash
# Activate environment
source ../mini-template-env/bin/activate

# Run all tests
python -m pytest tests/test_metrics.py -v

# Run specific test
python -m pytest tests/test_metrics.py::test_global_metrics_calculation -v
```
