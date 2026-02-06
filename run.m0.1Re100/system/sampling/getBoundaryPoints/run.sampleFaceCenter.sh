#!/bin/bash
#!/bin/bash
#
#SBATCH --job-name=lvs.sampleFaceCenter
#SBATCH --output=log.sampleFaceCenter
#
#SBATCH --ntasks=12
#SBATCH --time=0-12:00:00
#SBATCH --partition=imb,imb-resources,preemptible
#SBATCH --ear=off

echo "#############################"
echo "User:" $USER
echo "Date:" `date`
echo "Host:" `hostname`
echo "Directory:" `pwd`
echo "SLURM_JOBID:" $SLURM_JOBID
echo "SLURM_SUBMIT_DIR:" $SLURM_SUBMIT_DIR
echo "SLURM_JOB_NODELIST:" $SLURM_JOB_NODELIST
echo "SLURM_TASKS_PER_NODE:" $SLURM_TASKS_PER_NODE
echo "#############################"

#- Ensure only owner can read the output
umask 0077

export SLURM_COMP_VERBOSE=3
export SLURM_LOADER_VERBOSE=3

#- Script to generate smapling points for full-domain HF simulation
#- NOTE: Run from parentDIR=system/sampling/getBoundaryPoints directory
#- NOTE: Requires mesh of HF-domain of coupled simulation

#- Load modules
module purge
module load gcc/7.3.0
#- 
source /gpfs/home/nkumar001/tools/spack/share/spack/setup-env.sh
spack env activate preciceFoam 

#- Define paths
parentDIR=$(pwd)
coupleDIR="/scratch/nkumar001/OpenFOAM/rom4wt-local/precice.laminarVortexShedding/run.couple/hf-openfoam"

#- Generate patch coordinates
cd $coupleDIR
sampleDIR="system/sampling"
sampleFaceCenter bottom > ${sampleDIR}/faceCenter.bottom.dat
sampleFaceCenter top > ${sampleDIR}/faceCenter.top.dat
sampleFaceCenter inlet > ${sampleDIR}/faceCenter.inlet.dat
sampleFaceCenter outlet > ${sampleDIR}/faceCenter.outlet.dat

#- Move output
cd $parentDIR
mv ${coupleDIR}/${sampleDIR}/faceCenter.*.dat ${parentDIR}/

#- Remove lines
sed -i '1,29d' ${parentDIR}/faceCenter.*.dat
sed -i '$ d' ${parentDIR}/faceCenter.*.dat

#- Add offset
python perturbCoords.py --parentDIR $parentDIR