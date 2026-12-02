"""Chapter 17. A tiny quantum classifier and a fair comparison.

The task: points on a plane; class 1 is inside a circle, class 0 is in a ring around it.
We compare three models:
  1. logistic regression on (x, y): a linear boundary, a circle is beyond it;
  2. the same regression on (x, y, x², y²): one line of "feature engineering";
  3. a variational quantum classifier on two qubits with data re-uploading.
"""
from math import pi

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp
from scipy.optimize import minimize

rng = np.random.default_rng(17)


def make_data(n):
    """Half of the points in the circle r < 0.5, half in the ring 0.7 < r < 1."""
    inner, outer = n // 2, n - n // 2
    r = np.concatenate([rng.uniform(0, 0.5, inner), rng.uniform(0.7, 1.0, outer)])
    phi = rng.uniform(0, 2 * pi, n)
    X = np.column_stack([r * np.cos(phi), r * np.sin(phi)])
    y = np.concatenate([np.ones(inner), np.zeros(outer)])
    return X, y


X_train, y_train = make_data(80)
X_test, y_test = make_data(200)


# --- 1–2. Logistic regression: twenty lines of numpy ---------------------
def train_logistic(F, y, steps=3000, lr=0.5):
    F = np.column_stack([F, np.ones(len(F))])         # + the bias term
    w = np.zeros(F.shape[1])
    for _ in range(steps):
        p = 1 / (1 + np.exp(-F @ w))
        w -= lr * F.T @ (p - y) / len(y)              # gradient descent
    return w


def predict_logistic(w, F):
    F = np.column_stack([F, np.ones(len(F))])
    return (F @ w > 0).astype(float)


def squares(X):
    return np.column_stack([X, X ** 2])


w_lin = train_logistic(X_train, y_train)
w_sq = train_logistic(squares(X_train), y_train)
acc_lin = np.mean(predict_logistic(w_lin, X_test) == y_test)
acc_sq = np.mean(predict_logistic(w_sq, squares(X_test)) == y_test)


# --- 3. The quantum classifier -------------------------------------------
LAYERS = 3
x = ParameterVector("x", 2)                           # input data
theta = ParameterVector("θ", 4 * LAYERS)              # trainable weights

qc = QuantumCircuit(2)
for layer in range(LAYERS):
    qc.ry(pi * x[0], 0)                               # load the data...
    qc.ry(pi * x[1], 1)
    t = theta[4 * layer: 4 * layer + 4]
    qc.ry(t[0], 0)                                    # ...and rotate by trainable angles
    qc.ry(t[1], 1)
    qc.cz(0, 1)
    qc.rx(t[2], 0)
    qc.rx(t[3], 1)
# Parameter order in the circuit: x first, then θ (Qiskit sorts by name).
# The last rx on qubit 1 comes after the last CZ and doesn't affect ⟨Z₀⟩:
# formally there are 12 angles, 11 of them do any work.
EFFECTIVE = len(theta) - 1
order = list(qc.parameters)

estimator = StatevectorEstimator()
Z0 = SparsePauliOp("IZ")                              # ⟨Z⟩ on qubit 0
calls = 0          # how many times the circuit was evaluated (one point per evaluation)
batches = 0        # how many times Estimator was called


def scores(weights, X):
    """⟨Z₀⟩ for each point: +1 means confidently class 1, −1 confidently class 0."""
    global calls, batches
    calls += len(X)
    batches += 1
    values = {p: None for p in order}
    rows = []
    for point in X:
        for i, p in enumerate(theta):
            values[p] = weights[i]
        values[x[0]], values[x[1]] = point
        rows.append([values[p] for p in order])
    return estimator.run([(qc, Z0, np.array(rows))]).result()[0].data.evs


def loss(weights):
    s = scores(weights, X_train)
    return np.mean((s - (2 * y_train - 1)) ** 2)      # label 1 → +1, label 0 → −1


best = min((minimize(loss, rng.uniform(0, 2 * pi, len(theta)), method="COBYLA",
                     options={"maxiter": 400}) for _ in range(3)), key=lambda r: r.fun)
train_calls, train_batches = calls, batches
acc_q = np.mean((scores(best.x, X_test) > 0) == y_test)

print(f"training: {len(X_train)} points, test: {len(X_test)} points")
print(f"logistic regression on (x, y):          accuracy {acc_lin:.0%}, parameters {len(w_lin)}")
print(f"logistic regression on (x, y, x², y²):  accuracy {acc_sq:.0%}, parameters {len(w_sq)}")
print(f"quantum classifier, 2 qubits, {LAYERS} layers: accuracy {acc_q:.0%}, "
      f"parameters {len(theta)} (affecting the answer: {EFFECTIVE})")
print(f"circuit evaluations during training: {train_calls:,} ({train_batches:,} Estimator calls, "
      f"exact, no shots);\n  on hardware at ~1000 shots per evaluation that would be {train_calls * 1000:,} shots")
