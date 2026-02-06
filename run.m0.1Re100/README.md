# Standalone simulation

### Results
Instantaneous velocity magnitude field ($t=200$):
![Umag.t200.run.m0.1Re100](../img/Umag.t200.run.m0.1Re100.png)

History of lift and drag coefficients:
![plot_ClCd.run.m0.1Re100](../img/plot_ClCd.run.m0.1Re100.png)

### Known issue
Certain sampling points used for storing the field values cause the `pimpleFOam` solver to terminate before commencing the time iterations.
A solution that works is to edit `run.m0.1Re100/system/sampling/pointCloud.m0.1.overlap.dat` and change the line 775 as follows:

`( 0.900  -1.000  0.500 )` $\longrightarrow$ `( 0.901  -1.000  0.500 )`

For reference, the figure below shows the location of the point with respect to the 12 decomposition domains:
![featureEdges.pointx0.9y-1.0z0.5](../img/featureEdges.pointx0.9y-1.0z0.5.png)

## Changing mesh and/or Reynolds number
* Make a copy of this directory (recommended but optional).
* To change the mesh, replace the `cylinder.m*.msh` file with a new mesh and modify the `runscript.preprocess` to point to this file.
NOTE: Might need to run the preprocess script twice - once to generate the modified `run.m0.1Re100/constant/polyMesh` file which needs to be modified based on the instructions given in `runscript.preprocess`, and next to generate the decomposed case.
* To change the Reynolds number, edit the value of `nu` in `run.m0.1Re100/constant/transportProperties`. Remember, in this case $Re=1/\nu$.
NOTE: Consider making appropriate changes in `run.couple` and `run.overlap` too.