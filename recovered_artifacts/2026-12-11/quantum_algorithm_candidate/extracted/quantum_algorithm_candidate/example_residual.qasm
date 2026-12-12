OPENQASM 2.0;
include "qelib1.inc";
// Exact residual output distribution for a supplied verified certificate.
// Ancillas start and finish in |0>. Only controls are measured.
qreg q[3];
creg out[3];
h q[0];
h q[1];
h q[2];
h q[2];
ccx q[0],q[1],q[2];
h q[2];
h q[0];
h q[1];
h q[2];
measure q[0] -> out[0];
measure q[1] -> out[1];
measure q[2] -> out[2];
