#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#----------------------------------------------------------------------------
# Created By  : Nishant Kumar
# Created Date: 16/02/2023
# ---------------------------------------------------------------------------
""" 
Low-fidelity solver 
"""
from __future__ import division, print_function

import numpy as np
import pandas as po
import os
import sys
import argparse
import glob

import precice
from precice import action_write_initial_data, \
     action_read_iteration_checkpoint, action_write_iteration_checkpoint

# ---------------------------------------------------------------------------
# UTILITY FUNCTION(S)
# ---------------------------------------------------------------------------
#- List subdirectories (not recursive)
#- See: https://stackoverflow.com/a/800201/7473705
def get_subdir(dirID):
    return [name for name in os.listdir(dirID)
            if os.path.isdir(os.path.join(dirID, name))]

def loadSerialCSV(fileID):
    return np.squeeze(po.read_csv(fileID, 
                                  header=None, 
                                  delim_whitespace=True).to_numpy())

# ---------------------------------------------------------------------------
# SOLVER FUNCTION
# ---------------------------------------------------------------------------
def getProjectedField(phi, a, tInd):
    fieldProj = phi[:, 0, None] + phi@a

# ---------------------------------------------------------------------------
# INPUT
# ---------------------------------------------------------------------------
parser = argparse.ArgumentParser(description='LF solver')
parser.add_argument('-c', '--configurationFileName', 
                    help="Name of the xml config file.", 
                    nargs='?', 
                    type=str,
                    default="precice-config.xml")
parser.add_argument('-p', '--parentDIR', 
                    help="Location where the code is launched.", 
                    nargs='?', 
                    type=str)

try:
    args = parser.parse_args()
except SystemExit:
    print("preCICE configuration file not specified")
    quit()

nModes = 15 # 101 # 
snapsPATH = os.path.join(args.parentDIR,'..','..','run.m0.1Re100')
podPATH = os.path.join(args.parentDIR,'..','..','pod','pod.Re100.run.overlap.np32_p-U_N'+str(nModes))

# ---------------------------------------------------------------------------
# preCICE coupling
# ---------------------------------------------------------------------------
solver_process_index = 0
solver_process_size = 1
interface = precice.Interface("lf", args.configurationFileName, 
                              solver_process_index, solver_process_size)

dimensions = interface.get_dimensions()

#- Read coordinates
samplingDIR = os.path.join(snapsPATH,'system','sampling')
#- List of pointCloud* files (NOT full path)
coordFILEList = []
for f in os.listdir(samplingDIR):
    if f.startswith('pointCloud'):
        coordFILEList.append(os.path.basename(f))
#- Assign coordinate file 
if 'pointCloud.mask' in coordFILEList:
    coordFILE = os.path.join(samplingDIR,'pointCloud.mask')
    useInd = [0,1,2]
else:
    if 'pointCloud.xy' in coordFILEList:
        coordFILE = os.path.join(samplingDIR,'pointCloud.xy')
        useInd = [0,1,2]
    elif 'pointCloud.dat' in coordFILEList:
        coordFILE = os.path.join(samplingDIR,'pointCloud.dat')
        useInd = [1,2,3]
pts = po.read_csv(coordFILE, 
                  delim_whitespace=True, 
                  header=None, 
                  names=['x', 'y', 'z'], 
                  usecols=useInd)
grid = pts[['x', 'y', 'z']].to_numpy() #- 3D
nPts = grid.shape[0]

#- Read snapshots data
fieldDIR = os.path.join(snapsPATH,'postProcessing','internalField')
#- Select time directories
dirList = get_subdir(fieldDIR)
dirListFloat = np.array([float(i) for i in dirList])
#- Sort
sortInd = sorted(range(len(dirListFloat)), key=lambda k: dirListFloat[k])
dirList = [dirList[i] for i in sortInd]

#- Read field
pressure = loadSerialCSV(os.path.join(fieldDIR, dirList[0], 'cloud_p.xy'))
velocity = loadSerialCSV(os.path.join(fieldDIR, dirList[0], 'cloud_U.xy'))
#-
pressure = pressure[:, None]
velocity = velocity.reshape((nPts*3, 1), order='F')

#- Read time list
timeList = po.read_csv(os.path.join(podPATH, 'snapshotTimes'), 
                      delim_whitespace=True, 
                      header=None).to_numpy().squeeze()
nt = len(timeList)

#- Read POD data
modePressure = np.fromfile(os.path.join(podPATH, 'modes.p', 'mode.bin'), 
                    dtype=float)
modeVelocity = np.fromfile(os.path.join(podPATH, 'modes.U', 'mode.bin'), 
                    dtype=float)
modePressure = modePressure.reshape((nModes, nPts*1)).T
modeVelocity = modeVelocity.reshape((nModes, nPts*3)).T

#- Calculate coefficient (t=0)
aPressure = pressure.T@modePressure
aVelocity = velocity.T@modeVelocity

#- Mesh information
meshID = interface.get_mesh_id("lf-Mesh")
pressureGradientID = interface.get_data_id("PressureGradient", meshID)
pressureID = interface.get_data_id("Pressure", meshID)
velocityID = interface.get_data_id("Velocity", meshID)

vertexIDs = interface.set_mesh_vertices(meshID, grid)

t = 0
it = 1

#- preCICE defines timestep size of solver via precice-config.xml
precice_dt = interface.initialize()
dt = 0.01

if interface.is_action_required(action_write_initial_data()):
    predPressure = modePressure@aPressure.T #- + modePressure[:, 0, None]
    predVelocity = modeVelocity@aVelocity.T #- + modeVelocity[:, 0, None]
    #-
    predPressure = predPressure.squeeze()
    predVelocity = predVelocity.reshape((nPts, 3), order='F')
    #-
    interface.write_block_scalar_data(pressureID, vertexIDs, predPressure)
    interface.write_block_vector_data(velocityID, vertexIDs, predVelocity)
    interface.mark_action_fulfilled(action_write_initial_data())

interface.initialize_data()

if interface.is_read_data_available():
    pressureGradient = interface.read_block_scalar_data(pressureGradientID, vertexIDs)

while interface.is_coupling_ongoing():
    #- When an implicit coupling scheme is used, checkpointing is required
    if interface.is_action_required(action_write_iteration_checkpoint()):
        interface.mark_action_fulfilled(action_write_iteration_checkpoint())

    pressure = loadSerialCSV(os.path.join(fieldDIR, dirList[it], 'cloud_p.xy'))
    velocity = loadSerialCSV(os.path.join(fieldDIR, dirList[it], 'cloud_U.xy'))
    #-
    pressure = pressure[:, None]
    velocity = velocity.reshape((nPts*3, 1), order='F')

    #- Calculate coefficient (t=t_it)
    aPressure = pressure.T@modePressure
    aVelocity = velocity.T@modeVelocity

    #- Potentially adjust non-matching timestep sizes
    dt = np.min([dt, precice_dt])

    predPressure = modePressure@aPressure.T #- + modePressure[:, 0, None]
    predVelocity = modeVelocity@aVelocity.T #- + modeVelocity[:, 0, None]
    #-
    predPressure = predPressure.squeeze()
    predVelocity = predVelocity.reshape((nPts, 3), order='F')
    #- 
    interface.write_block_scalar_data(pressureID, vertexIDs, predPressure.squeeze())
    interface.write_block_vector_data(velocityID, vertexIDs, predVelocity)

    precice_dt = interface.advance(dt)

    pressureGradient = interface.read_block_scalar_data(pressureGradientID, vertexIDs)

    #- Not yet converged
    if interface.is_action_required(action_read_iteration_checkpoint()):
        interface.mark_action_fulfilled(action_read_iteration_checkpoint())
    #- Converged, timestep complete
    else: 
        t += precice_dt
    it += 1

interface.finalize()
