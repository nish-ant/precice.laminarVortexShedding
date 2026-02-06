## Overlap domain-coupled simulation

The coupling configuration is same as that shown in the `run.couple` case.

### Preprocess
In this case, the POD reconstructed values on the overlap domain is coupled to the simulation performed in the inner domain.
A zoomed view of the near-cylinder mesh shows the simulation mesh (red) and the location of the points (blue) used for storing the field values:
![mesh.submesh.overlap.m0.1.zoom](../img/mesh.submesh.overlap.m0.1.zoom.png)

### Results
Instantaneous velocity magnitude field ($t=200$) of the simulation domain (foreground) overlapped over the same obtained for the standalone simulation (background, dimmed):
![Umag.t200.run.overlap.m0.1Re100](../img/Umag.t200.run.overlap.m0.1Re100.png)

History of lift and drag coefficients obtained from the simulation over the inner domain (bold line) compared with the same for the standalone simulation (thin line) from the start of the coupling at $t=150$:
![plot_ClCd.run.pod.overlap-precice](../img/plot_ClCd.run.pod.overlap-precice.png)
