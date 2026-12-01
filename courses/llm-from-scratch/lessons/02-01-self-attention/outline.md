# Self-attention, step by step
- Attention as a weighted average over the sequence
- Queries, keys, values as learned projections
- Scaled dot-product attention: softmax(QK^T / sqrt(d_k)) V
- Causal mask
- Implement it in 20 lines of PyTorch and check shapes in Jupyter
