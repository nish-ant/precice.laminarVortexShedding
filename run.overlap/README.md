## Overlap domain-coupled simulation

The coupling configuration is same as that shown in the `run.couple` case.

### Preprocess
In this case, the POD reconstructed values on the overlap domain is coupled to the simulation performed in the inner domain.
A zoomed view of the near-cylinder mesh shows the simulation mesh (red) and the location of the points (blue) used for storing the field values:
![mesh.submesh.overlap.m0.1.zoom](../img/mesh.submesh.overlap.m0.1.zoom.png)

### Results
The results of coupled simulation using the POD reconstructed field values (number of modes=15, RIC=1) of the snapshot data in the overlap domain is shown.

Instantaneous velocity magnitude field ($t=200$) of the simulation domain (foreground) overlapped over the same obtained for the standalone simulation (background, dimmed):
![Umag.t200.run.overlap.m0.1Re100](../img/Umag.t200.run.overlap.m0.1Re100.png)

History of lift and drag coefficients obtained from the simulation over the inner domain (bold line) compared with the same for the standalone simulation (thin line) from the start of the coupling at $t=150$:
![plot_ClCd.run.pod.overlap-precice](../img/plot_ClCd.run.pod.N15.overlap-precice.png)

Output of `tools/test.checkOutputPOD.py` to compare the solution error of the simulation and the POD reconstruction error:
```
Post-evaluation boundary data error...
Solution error p: mean=0.0076002581628847555, max=0.13036141067475748
POD error, Field p: mean=2.1220419078153334e-06, max=1.9245237998577842e-05
Solution error U: mean=0.0034414873069350317, max=0.0429443804620995
POD error, Field U: mean=6.354942944261034e-07, max=4.281916394448658e-06
```
![plot_overlap_relError](../img/plot_overlap_relError.png)
