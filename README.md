# Safe Route Lahore

A route planner for women walking alone at night in Gulberg III, Lahore. CSC 241 Artificial Intelligence final project, Fall 2026.

**Live app: https://safero.streamlit.app/**

The safety data is synthetic (simulated), so do not use it for real travel decisions.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

To rebuild the data and the decision tree: `python generate_data.py`, then `python train_models.py`.
