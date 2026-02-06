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

inputPATH = os.path.join(args.parentDIR,'..','..','run.m0.1Re100')

# ---------------------------------------------------------------------------
# preCICE coupling
# ---------------------------------------------------------------------------
solver_process_index = 0
solver_process_size = 1
interface = precice.Interface("lf", args.configurationFileName, 
                              solver_process_index, solver_process_size)

dimensions = interface.get_dimensions()

#- Read coordinates
samplingDIR = os.path.join(inputPATH,'system','sampling')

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

#- Read data
fieldDIR = os.path.join(inputPATH,'postProcessing','internalField')
#- Select time directories
dirList = get_subdir(fieldDIR)
dirListFloat = np.array([float(i) for i in dirList])
#- Sort
sortInd = sorted(range(len(dirListFloat)), key=lambda k: dirListFloat[k])
dirList = [dirList[i] for i in sortInd]

#- Read field
pressure = loadSerialCSV(os.path.join(fieldDIR, dirList[0], 'cloud_p.xy'))
velocity = loadSerialCSV(os.path.join(fieldDIR, dirList[0], 'cloud_U.xy'))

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
    interface.write_block_scalar_data(pressureID, vertexIDs, pressure)
    interface.write_block_vector_data(velocityID, vertexIDs, velocity)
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

    #- Potentially adjust non-matching timestep sizes
    dt = np.min([dt, precice_dt])

    interface.write_block_scalar_data(pressureID, vertexIDs, pressure)
    interface.write_block_vector_data(velocityID, vertexIDs, velocity)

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
