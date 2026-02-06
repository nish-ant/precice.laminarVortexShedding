#!/bin/bash
set -e # -u

#- Parse arguments
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -n|--nprocs) nprocs="$2"; shift ;;
        *) echo "Unknown parameter passed: $1"; exit 1 ;;
    esac
    shift
done

unset LD_LIBRARY_PATH

#- Source the bash profile and then call the appropriate OpenFOAM version function
echo "Sourcing the bash profile, loading modules, and setting the OpenFOAM environment variables..."
source /gpfs/home/nkumar001/.bash_profile
module purge
module load gcc/7.3.0
#
module load Openblas/0.3.6
module load hdf5/1.10.5/openmpi_4.0.2/gcc_7.3.0
#
source /gpfs/home/nkumar001/tools/spack/share/spack/setup-env.sh
spack env activate preciceFoam 
#
export OPENFAST_DIR=/gpfs/home/$USER/tools/OpenFAST/install
export HDF5_DIR=/gpfs/softs/contrib/apps/hdf5/1.10.5
export BLASLIB="/gpfs/softs/contrib/apps/Openblas/0.3.6/lib -lopenblas"
#
export SOWFA_DIR=$WM_PROJECT_USER_DIR/SOWFA6
export SOWFA_APPBIN=$SOWFA_DIR/platforms/$WM_OPTIONS/bin
export SOWFA_LIBBIN=$SOWFA_DIR/platforms/$WM_OPTIONS/lib
export LD_LIBRARY_PATH=$SOWFA_LIBBIN:$OPENFAST_DIR/lib:$BLASLIB:$LD_LIBRARY_PATH
export PATH=$SOWFA_APPBIN:$OPENFAST_DIR/bin:$PATH

#- Set Open MPI MCA parameters
export OMPI_MCA_oob=tcp
export OMPI_MCA_btl_openib_allow_ib=1
export OMPI_MCA_btl_tcp_if_include=ib0

#- Clean case
# ./clean.sh

#- Input
ms="m0.1"
tStart=150

#- Precursor simulation
mapFieldsSource="../../run.m0.1Re100"

#- Erase coordinates: Specify last time directory to ignore 
#-      'none'  : Run for all time steps
#-      'auto'  : Automatically detect last time directory and replace with a (int/float) value
#-      <value> : (int/float) Specify valid last time step from postProcessing/internalField
#- NOTE: Only applicable for cronEraseFlag=0.
lastTimeErase='none'

parentDIR=$(pwd)

#- Automatically detect last time directory for coordinate erase
#- NOTE: Replace variable $lastTimeErase with the time value instead of creating a new variable
timeEraseFile=$parentDIR/postProcessing/internalField/listDif.tmp
if [ "$lastTimeErase" == "auto" -a -f "$timeEraseFile" ]; then
    lastTimeErase=$(tac $timeEraseFile |egrep -m 1 .)
fi

start=`date +%s.%N`

#- Get the control dictionary for preprocessing
cp system/controlDict.0 system/controlDict

#- Launch using primitive commands
#--------------------------------------------------
#- Convert gmsh to OpenFOAM
#- NOTE: Modification in constant/polyMesh/boundary: 
#-      frontAndBack
#-          type            empty;
#-          physicalType    empty;
#-          inGroups        1(empty);
#-          nFaces          ...;
#-          startFace       ...;
#-      cylinderWalls
#-          type            wall;
#-          physicalType    wall;
#-          inGroups        1(wall);
#-          nFaces          ...;
#-          startFace       ...;
boundaryFile="constant/polyMesh/boundary.${ms}"
if [ -f "$boundaryFile" ]; then
    echo "WARNING: File constant/polyMesh/boundary exists. Verify if correct."
    mv $boundaryFile ${boundaryFile}.bak
else
    echo "ERROR: Failed to find constant/polyMesh/boundary. Run gmshToFoam."
    # exit 1
fi

gmshToFoam cylinder.${ms}.msh -noFunctionObjects > log.gmshToFoam 2>&1

#- Restore boundaryFile
mv ${boundaryFile}.bak "constant/polyMesh/boundary"

#- Generate start time directory
cp -r 0 ${tStart}

#- Preprocess
if [ "$nprocs" -gt 1 ]; then
    renumberMesh -overwrite > log.renumberMesh 2>&1
    decomposePar > log.decomposePar 2>&1
    # echo "Running mapFields from $mapFieldsSource to $parentDIR"
    mapFields $mapFieldsSource -sourceTime $tStart -parallelSource -parallelTarget > log.mapFields 2>&1
    # reconstructPar -latestTime > log.reconstructPar.$runNumber 2>&1
    # foamToVTK -noZero > log.foamToVTK.$runNumber 2>&1
elif [ "$nprocs" -eq 1 ]; then
    mapFields $mapFieldsSource -sourceTime $tStart > log.mapFields 2>&1
else
    echo "ERROR: Check number of processors assigned"
    exit 1
fi

checkMesh > log.checkMesh 2>&1

#- Copy faceCenter coordinates
sampleDIR="system/sampling/getBoundaryPoints"
mkdir -p $sampleDIR
cp ${mapFieldsSource}/${sampleDIR}/faceCenter.dat ${sampleDIR}/

#- Get the control dictionary for solver
cp system/controlDict.1 system/controlDict

#- Solve
if [ "$nprocs" -gt 1 ]; then
    mpirun -np $np -hostfile hosts.hf icoFoam -parallel > log.icoFoam 2>&1
    reconstructPar -latestTime > log.reconstructPar 2>&1
elif [ "$nprocs" -eq 1 ]; then
    pimpleFoam > log.pimpleFoam 2>&1
fi

foamToVTK -latestTime > log.foamToVTK 2>&1

touch hf-openfoam.foam

. ../tools/openfoam-remove-empty-dirs.sh && openfoam_remove_empty_dirs
#--------------------------------------------------

end=`date +%s.%N`

#- Erase boundary files
cronEraseFlag=0
lastTimeErase='none'
endFlag=0
snapsBoundaryDIR=$parentDIR/postProcessing/boundaryField
coordBoundaryFILE=$parentDIR/system/sampling/getBoundaryPoints/faceCenter.dat
if [ -d $snapsBoundaryDIR ]; then
    stage="boundary"
    start=`date +%s.%N`
    $parentDIR/system/sampling/eraseCoordinatesAuto.sh \
        $snapsBoundaryDIR $coordBoundaryFILE $endFlag $lastTimeErase $cronEraseFlag \
        > $parentDIR/log.eraseCoordinates.$stage 2>&1
    end=`date +%s.%N`
    echo "Time elapsed for erasing boundary coordinates:" $( echo "$end - $start" | bc -l )
fi

echo "HF: Runtime:" $( echo "$end - $start" | bc -l )
