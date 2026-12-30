# Cancellation Policy
## 1. Before dispatch
A cancellation request before dispatch should be routed for order cancellation review. The current demo backend does not implement a cancellation tool, so the agent must not claim that it has cancelled an order.

## 2. After dispatch
If the order has shipped, explain the recorded shipment status and refer to the Return Policy. Do not claim that a carrier intercept or cancellation has occurred unless a backend action confirms it.

## 3. Refunds
Cancellation and refund are separate operations. A refund must use the eligibility engine and the human approval workflow.
