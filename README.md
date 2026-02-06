# Test case: 2D laminar vortex shedding using OpenFOAM and preCICE

This case consists of a 2D simulation of an incompressinble flow over a cylinder resulting in laminar vortex shedding (LVS). The case is divided into two subparts:

* Standalone fluid simulation using OpenFOAM's incompressible solver `pimpleFoam` (see `run.m0.1Re100`).

* Coupled simulations using the field values on the boundary of the mesh (see `run.couple`), or the POD reconstructed values on a overlap domain (see `run.overlap`).

NOTE: The nomenclature `run.m0.1Re100` indicates the characteristic mesh size of $\Delta x = \Delta y = 0.1$ and a Reynolds number of $Re=100$. Refer [run.m0.1Re100/README.md](run.m0.1Re100/README.md) for instructions to change these parameters .

The simulation domain is set up as follows:

![cylinder.m0.1.coupling.annotated](img/cylinder.m0.1.coupling.annotated.png)

Here the inner domain of size _1D_ near the cylinder is treated as the computational domain during coupled simulation.

The meshing tool [GMSH](https://gmsh.info/) is used to generate the mesh. 
The meshes for the standalone simulation (black) and the coupled simulation (red) are shown here:

![mesh.submesh.m0.1](img/mesh.submesh.m0.1.png)

Here it is ensured that the mesh for the coupled simulation is identical to the mesh in that domain for the standalone simulation.

> OpenFOAM by default only works with 3D mesh elements, so some special steps need to be applied to create a 2D mesh.
See: [2D Mesh Tutorial using GMSH](https://openfoamwiki.net/index.php/2D_Mesh_Tutorial_using_GMSH)

## Standalone simulation
This is the first step where the snapshot data is generated from the simulation performed over the full computational domain.
In this case, the snapshot data consists of pressure (`p`) and velocity (`U`) field values stored at a time step of $\Delta t=0.01$ in the periodic vortex shedding regime from $t=150$ to $200$.
NOTE: All the job scripts are formatted to be launched as [slurm](https://slurm.schedmd.com/quickstart.html) tasks on the [MCIA](https://redmine.mcia.fr/projects/cluster-curta/wiki) cluster and modifications might be needed to make it run on other machines.
```bash
>>> cd run.m0.1Re100/
>>> sbatch runscript.preprocess
>>> sbatch runscript.solve.1
```
This will generate snapshots in the `run.m0.1Re100/postProcessing` directory. 
Once the standalone simulation is performed, there are two alternatives to perform coupled simulation:

![cylinder.m0.1.coupling.types](img/cylinder.m0.1.coupling.types.png)

## Intermediate step to couple POD reconstructed field value
The POD basis is obtained based on the snapshot data:
```bash
>>> cd pod/
>>> sbatch runscript.pod
```
The snapshot data may correspond to the sub-mesh boundary or the overlap domain, which can be selected by setting either `caseID='couple'` or `caseID='overlap'`, respectively in the script `pod/runscript.pod`.

## Boundary-coupled simulation
This step uses preCICE's adapter to couple the boundary data generated during the standalone simulation with the OpenFOAM simulation in the inner domain. 
The coupled simulation is launched as follows:
```bash
>>> cd run.couple/
>>> sbatch run.of-py.sh
```
The script `run.of-py.sh` can be modified to run the coupled simulation using the pre-saved or POD reconstructed field values of the snapshot data over the sub-mesh boundary by setting either `caseID='boundaryValue'` or `caseID='pod'`, respectively.

## Overlap domain-coupled simulation
In this case, the preCICE's adapter is used to couple the overlap domain data reconstructed from the POD basis with the OpenFOAM simulation in the inner domain.
The coupled simulation is launched as follows:
```bash
>>> cd run.overlap/
>>> sbatch run.of-py.sh
```
Similar to the previous case, the script `run.of-py.sh` can be modified to run the coupled simulation using the pre-saved or POD reconstructed field values of the snapshot data in the overlap domain by setting either `caseID='internalValue'` or `caseID='pod'`, respectively.

## Dependencies
This case was tested using OpenFOAM and preCICE build within a [Spack](https://precice.org/installation-spack.html) environment.
The environment can be [reproduced](https://spack-tutorial.readthedocs.io/en/latest/tutorial_environments.html#reproducing-an-environment) using the files provided in the `spack-env-files` directory.