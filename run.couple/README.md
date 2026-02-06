## Boundary-coupled simulation

## Coupling configuration
![config.lvs-couple.of-py](../img/config.lvs-couple.of-py.png)
Here `lf` = low-fidelity participant, `hf` = high-fidelity participant.
It must be noted that even though the `PressureGradient` information is passed from the `hf` participant, the `lf` participant does not use or alter this value.

### Preprocess
In this case, the snapshot data stored on the boundary (shown in red in the figure below) is coupled to the simulation performed in the inner domain:
![mesh.submesh.couple.boundary](../img/mesh.submesh.couple.boundary.png)

A zoomed view of the near-cylinder mesh shows the simulation mesh (red) and the location of the points (blue) used for storing the field values:
![mesh.submesh.couple.faceCenter.m0.1.zoom](../img/mesh.submesh.couple.faceCenter.m0.1.zoom.png)

### Results
The results of coupled simulation using the POD reconstructed field values (number of modes=15, RIC=1) of the snapshot data over the sub-mesh boundary is shown.

Instantaneous velocity magnitude field ($t=200$) of the simulation domain (foreground) overlapped over the same obtained for the standalone simulation (background, dimmed):
![Umag.t200.run.couple.m0.1Re100](../img/Umag.t200.run.couple.m0.1Re100.png)

History of lift and drag coefficients obtained from the simulation over the inner domain (bold line) compared with the same for the standalone simulation (thin line) from the start of the coupling at $t=150$:
![plot_ClCd.run.couple-precice](../img/plot_ClCd.run.pod.N15.couple-precice.png)

Output of `tools/test.checkOutputPOD.py` to compare the solution error of the simulation and the POD reconstruction error:
```
Post-evaluation boundary data error...
Solution error p: mean=0.00037428817166636127, max=0.0030185282393944504
POD error, Field p: mean=2.1220419078153334e-06, max=1.9245237998577842e-05
Solution error U: mean=0.0003256727273036276, max=0.0018324784251247503
POD error, Field U: mean=6.354942944261034e-07, max=4.281916394448658e-06
```
![plot_couple_relError](../img/plot_couple_relError.png)
