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
import scipy.linalg as la
import os
import sys
import argparse

import precice
from precice import action_write_initial_data, \
                    action_read_iteration_checkpoint, \
                    action_write_iteration_checkpoint

# ---------------------------------------------------------------------------
# UTILITY FUNCTION(S)
# ---------------------------------------------------------------------------
def loadSerialCSV(fileID):
    return np.squeeze(po.read_csv(fileID, 
                                  header=None, 
                                  delim_whitespace=True).to_numpy())
def solveMin(A,b):
    # p = la.solve(A, b, 
    #             lower=False, 
    #             overwrite_a=False, 
    #             overwrite_b=False, 
    #             check_finite=True, 
    #             assume_a='gen', 
    #             transposed=False)
    p, _, _, _ = la.lstsq(A, b, 
                cond=None, 
                overwrite_a=False, 
                overwrite_b=False, 
                check_finite=True, 
                lapack_driver=None)
    return p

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
tStart = 90 # 150.005
dtSnap = 0.01
dt = dtSnap
snapsPATH = os.path.join(args.parentDIR,'..','hf-openfoam-galfree')
podPATH = os.path.join(args.parentDIR,'..','..','pod','pod.Re100.run.overlap.x-3x15y-3y3.galfree.np32_p-U_N'+str(nModes))
# podPATH = os.path.join(args.parentDIR,'..','..','pod','pod.Re100.run.couple.galfree.np32_p-U_N'+str(nModes))

# ---------------------------------------------------------------------------
# preCICE coupling
# ---------------------------------------------------------------------------
solver_process_index = 0
solver_process_size = 1
interface = precice.Interface("lf", 
                              args.configurationFileName, 
                              solver_process_index, 
                              solver_process_size)

dimensions = interface.get_dimensions()

#- Read snapshots and coordinates data
fieldDIR = os.path.join(snapsPATH,'postProcessing','internalField')
# fieldDIR = os.path.join(snapsPATH,'postProcessing','boundaryField')

#- Read field at t=0
snapData = loadSerialCSV(os.path.join(fieldDIR, '{0:.12g}'.format(tStart), 'cloud_p.xy'))
pressure = snapData[:, 3:]
snapData = loadSerialCSV(os.path.join(fieldDIR, '{0:.12g}'.format(tStart), 'cloud_U.xy'))
velocity = snapData[:, 3:]
#-
grid = snapData[:, :3]
nPts = grid.shape[0]
#-
# pressure = pressure[:, None]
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

#- Mesh information
lfmeshID = interface.get_mesh_id("lf-Mesh")
hfmeshID = interface.get_mesh_id("hf-Mesh")
pressureGradientID = interface.get_data_id("PressureGradient", lfmeshID)
pressureID = interface.get_data_id("Pressure", lfmeshID)
velocityID = interface.get_data_id("Velocity", lfmeshID)
vertexIDs = interface.set_mesh_vertices(lfmeshID, grid)

#- TEST
# aPressureTest = np.fromfile(os.path.join(podPATH, 'chronos.p', 'chronos.bin'), 
#                     dtype=float)
# aVelocityTest = np.fromfile(os.path.join(podPATH, 'chronos.U', 'chronos.bin'), 
#                     dtype=float)
# aPressureTest = aPressureTest.reshape((nModes, nt)).T
# aVelocityTest = aVelocityTest.reshape((nModes, nt)).T

#- TEST - Using saved snapshots as reference
# #- Read snapshots data
# def get_subdir(dirID):
#     return [name for name in os.listdir(dirID)
#             if os.path.isdir(os.path.join(dirID, name))]
# #- Snapshot path
# snapsRefPATH = os.path.join(args.parentDIR,'..','..','run.m0.1Re100')
# fieldRefDIR = os.path.join(snapsRefPATH,'postProcessing','internalField')
# #- Select time directories
# dirList = get_subdir(fieldRefDIR)
# dirListFloat = np.array([float(i) for i in dirList])
# #- Sort
# sortInd = sorted(range(len(dirListFloat)), key=lambda k: dirListFloat[k])
# dirList = [dirList[i] for i in sortInd]
# #- Read field
# pressure = loadSerialCSV(os.path.join(fieldRefDIR, dirList[0], 'cloud_p.xy'))
# velocity = loadSerialCSV(os.path.join(fieldRefDIR, dirList[0], 'cloud_U.xy'))
# pressure = pressure[:, None]
# velocity = velocity.reshape((nPts*3, 1), order='F')
# #- Calculate coefficient (t=0)
# aPressure = pressure.T@modePressure
# aVelocity = velocity.T@modeVelocity

t = tStart
it = 0

#- preCICE defines timestep size of solver via precice-config.xml
precice_dt = interface.initialize()

if interface.is_read_data_available():
    pressureGradient = interface.read_block_scalar_data(pressureGradientID, vertexIDs)

if interface.is_action_required(action_write_initial_data()):
    #- Calculate coefficient at t=0
    aPressure = solveMin(modePressure.T@modePressure, modePressure.T@pressure)
    aVelocity = solveMin(modeVelocity.T@modeVelocity, modeVelocity.T@velocity)
    # aPressure = pressure.T@modePressure
    # aVelocity = velocity.T@modeVelocity
    # aPressure = aPressureTest[0,:]
    # aVelocity = aVelocityTest[0,:]

    predPressure = modePressure@aPressure #- .T + modePressure[:, 0, None]
    predVelocity = modeVelocity@aVelocity #- .T + modeVelocity[:, 0, None]
    #-
    predPressure = predPressure.squeeze()
    predVelocity = predVelocity.reshape((nPts, 3), order='F')

    interface.write_block_scalar_data(pressureID, vertexIDs, predPressure)
    interface.write_block_vector_data(velocityID, vertexIDs, predVelocity)
    interface.mark_action_fulfilled(action_write_initial_data())

interface.initialize_data()

while interface.is_coupling_ongoing():
    #- When an implicit coupling scheme is used, checkpointing is required
    if interface.is_action_required(action_write_iteration_checkpoint()):
        interface.mark_action_fulfilled(action_write_iteration_checkpoint())

    if interface.is_read_data_available():
        pressureGradient = interface.read_block_scalar_data(pressureGradientID, vertexIDs)

    if interface.is_write_data_required(precice_dt):
        snapData = loadSerialCSV(os.path.join(fieldDIR, '{0:.12g}'.format(t), 'cloud_p.xy'))
        pressure = snapData[:, 3:]
        snapData = loadSerialCSV(os.path.join(fieldDIR, '{0:.12g}'.format(t), 'cloud_U.xy'))
        velocity = snapData[:, 3:]
        #-
        # pressure = pressure[:, None]
        velocity = velocity.reshape((nPts*3, 1), order='F')

        #- Calculate coefficient (t=t_it)
        aPressure = solveMin(modePressure.T@modePressure, modePressure.T@pressure)
        aVelocity = solveMin(modeVelocity.T@modeVelocity, modeVelocity.T@velocity)

        predPressure = modePressure@aPressure #- .T + modePressure[:, 0, None]
        predVelocity = modeVelocity@aVelocity #- .T + modeVelocity[:, 0, None]
        #- 
        predPressure = predPressure.squeeze()
        predVelocity = predVelocity.reshape((nPts, 3), order='F')

    if interface.is_action_required(action_write_iteration_checkpoint()):
        interface.mark_action_fulfilled(action_write_iteration_checkpoint())

    interface.write_block_scalar_data(pressureID, vertexIDs, predPressure.squeeze())
    interface.write_block_vector_data(velocityID, vertexIDs, predVelocity)

    #- Potentially adjust non-matching timestep sizes
    precice_dt = interface.advance(dt)
    dt = np.min([dt, precice_dt])

    it += 1
    t = tStart + it*dt # dtSnap

    #- Not yet converged
    if interface.is_action_required(action_read_iteration_checkpoint()):
        interface.mark_action_fulfilled(action_read_iteration_checkpoint())
    # #- Converged, timestep complete
    # else: 
    #     t += precice_dt

interface.finalize()







# # ---------------------------------------------------------------------------
# def get_subdir(dirID):
#     return [name for name in os.listdir(dirID)
#             if os.path.isdir(os.path.join(dirID, name))]
# nModes = 15 # 101 # 
# snapsPATH = os.path.join(args.parentDIR,'..','..','run.m0.1Re100')
# podPATH = os.path.join(args.parentDIR,'..','..','pod','pod.Re100.run.overlap.x-3x15y-3y3.galfree.np32_p-U_N'+str(nModes))
# # podPATH = os.path.join(args.parentDIR,'..','..','pod','pod.Re100.run.couple.np32_p-U_N'+str(nModes))

# # ---------------------------------------------------------------------------
# # preCICE coupling
# # ---------------------------------------------------------------------------
# solver_process_index = 0
# solver_process_size = 1
# interface = precice.Interface("lf", args.configurationFileName, 
#                               solver_process_index, solver_process_size)

# dimensions = interface.get_dimensions()

# #- Read coordinates
# samplingDIR = os.path.join(snapsPATH,'system','sampling')
# #- List of pointCloud* files (NOT full path)
# coordFILEList = []
# for f in os.listdir(samplingDIR):
#     if f.startswith('pointCloud'):
#         coordFILEList.append(os.path.basename(f))
# #- Assign coordinate file 
# if 'pointCloud.mask' in coordFILEList:
#     coordFILE = os.path.join(samplingDIR,'pointCloud.mask')
#     useInd = [0,1,2]
# else:
#     if 'pointCloud.xy' in coordFILEList:
#         coordFILE = os.path.join(samplingDIR,'pointCloud.xy')
#         useInd = [0,1,2]
#     elif 'pointCloud.dat' in coordFILEList:
#         coordFILE = os.path.join(samplingDIR,'pointCloud.dat')
#         useInd = [1,2,3]
# #-
# # coordFILE = os.path.join(samplingDIR,'getBoundaryPoints','faceCenter.xy')
# # useInd = [0,1,2]
# #- 
# pts = po.read_csv(coordFILE, 
#                   delim_whitespace=True, 
#                   header=None, 
#                   names=['x', 'y', 'z'], 
#                   usecols=useInd)
# grid = pts[['x', 'y', 'z']].to_numpy() #- 3D
# nPts = grid.shape[0]

# #- Read snapshots data
# fieldDIR = os.path.join(snapsPATH,'postProcessing','internalField')
# # fieldDIR = os.path.join(snapsPATH,'postProcessing','boundaryField')
# #- Select time directories
# dirList = get_subdir(fieldDIR)
# dirListFloat = np.array([float(i) for i in dirList])
# #- Sort
# sortInd = sorted(range(len(dirListFloat)), key=lambda k: dirListFloat[k])
# dirList = [dirList[i] for i in sortInd]

# #- Read field
# pressure = loadSerialCSV(os.path.join(fieldDIR, dirList[0], 'cloud_p.xy'))
# velocity = loadSerialCSV(os.path.join(fieldDIR, dirList[0], 'cloud_U.xy'))
# #-
# pressure = pressure[:, None]
# velocity = velocity.reshape((nPts*3, 1), order='F')

# #- Read time list
# timeList = po.read_csv(os.path.join(podPATH, 'snapshotTimes'), 
#                       delim_whitespace=True, 
#                       header=None).to_numpy().squeeze()
# nt = len(timeList)

# #- Read POD data
# modePressure = np.fromfile(os.path.join(podPATH, 'modes.p', 'mode.bin'), 
#                     dtype=float)
# modeVelocity = np.fromfile(os.path.join(podPATH, 'modes.U', 'mode.bin'), 
#                     dtype=float)
# modePressure = modePressure.reshape((nModes, nPts*1)).T
# modeVelocity = modeVelocity.reshape((nModes, nPts*3)).T

# #- Calculate coefficient (t=0)
# aPressure = pressure.T@modePressure
# aVelocity = velocity.T@modeVelocity

# #- Mesh information
# meshID = interface.get_mesh_id("lf-Mesh")
# pressureGradientID = interface.get_data_id("PressureGradient", meshID)
# pressureID = interface.get_data_id("Pressure", meshID)
# velocityID = interface.get_data_id("Velocity", meshID)

# vertexIDs = interface.set_mesh_vertices(meshID, grid)

# t = 0
# it = 1

# #- preCICE defines timestep size of solver via precice-config.xml
# precice_dt = interface.initialize()
# dt = 0.01

# # if interface.is_action_required(action_write_initial_data()):
# #     predPressure = modePressure@aPressure.T #- + modePressure[:, 0, None]
# #     predVelocity = modeVelocity@aVelocity.T #- + modeVelocity[:, 0, None]
# #     #-
# #     predPressure = predPressure.squeeze()
# #     predVelocity = predVelocity.reshape((nPts, 3), order='F')
# #     #-
# #     interface.write_block_scalar_data(pressureID, vertexIDs, predPressure)
# #     interface.write_block_vector_data(velocityID, vertexIDs, predVelocity)
# #     interface.mark_action_fulfilled(action_write_initial_data())
# # interface.initialize_data()

# # if interface.is_read_data_available():
# #     pressureGradient = interface.read_block_scalar_data(pressureGradientID, vertexIDs)

# while interface.is_coupling_ongoing():
#     #- When an implicit coupling scheme is used, checkpointing is required
#     if interface.is_action_required(action_write_iteration_checkpoint()):
#         interface.mark_action_fulfilled(action_write_iteration_checkpoint())

#     if interface.is_read_data_available():
#         pressureGradient = interface.read_block_scalar_data(pressureGradientID, vertexIDs)

#     if interface.is_write_data_required(precice_dt):
#         # pressure = loadSerialCSV(os.path.join(fieldDIR, dirList[it], 'cloud_p.xy'))
#         # velocity = loadSerialCSV(os.path.join(fieldDIR, dirList[it], 'cloud_U.xy'))
#         # #-
#         # pressure = pressure[:, None]
#         # velocity = velocity.reshape((nPts*3, 1), order='F')

#         pressure = np.zeros_like(pressure)
#         velocity = np.zeros_like(velocity)

#         #- Calculate coefficient (t=t_it)
#         aPressure = pressure.T@modePressure
#         aVelocity = velocity.T@modeVelocity

#         predPressure = modePressure@aPressure.T #- + modePressure[:, 0, None]
#         predVelocity = modeVelocity@aVelocity.T #- + modeVelocity[:, 0, None]
#         #-
#         predPressure = predPressure.squeeze()
#         predVelocity = predVelocity.reshape((nPts, 3), order='F')

#     if interface.is_action_required(action_write_iteration_checkpoint()):
#         interface.mark_action_fulfilled(action_write_iteration_checkpoint())

#     interface.write_block_scalar_data(pressureID, vertexIDs, predPressure.squeeze())
#     interface.write_block_vector_data(velocityID, vertexIDs, predVelocity)

#     #- Potentially adjust non-matching timestep sizes
#     precice_dt = interface.advance(dt)
#     dt = np.min([dt, precice_dt])
    
#     #- Not yet converged
#     if interface.is_action_required(action_read_iteration_checkpoint()):
#         interface.mark_action_fulfilled(action_read_iteration_checkpoint())
#     # #- Converged, timestep complete
#     # else: 
#     #     t += precice_dt
#     it += 1

# interface.finalize()
