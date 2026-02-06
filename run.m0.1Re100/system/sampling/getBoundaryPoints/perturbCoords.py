#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#----------------------------------------------------------------------------
# Created By  : Nishant Kumar
# Created Date: 25/02/2023
# ---------------------------------------------------------------------------
""" 
Add offset to saved coordinate
"""
import numpy as np
import pandas as po
import argparse
import glob
import os

# ---------------------------------------------------------------------------

#- Read arguments
#- SEE: https://stackoverflow.com/a/32763023/7473705
CLI = argparse.ArgumentParser(description='Add offset to saved coordinates')
CLI.add_argument('--parentDIR', 
                help="parent case directory", 
                nargs='?', 
                type=str,
                default="./../../..")
try:
    args = CLI.parse_args()
except SystemExit:
    print("Check inputs")
    quit()

#- File list
parentDIR = args.parentDIR
# sampleDIR = os.path.join(parentDIR,'system','sampling','getBoundaryPoints')
sampleDIR = args.parentDIR
coordFileList = glob.glob(os.path.join(sampleDIR,'faceCenter.*.dat'))

#- Perturb coordinates
offset = 0 # 0.005
useInd = [1,2,3]
prec = ' %.12f '
ncoords = 3
for f in coordFileList:
    pts = po.read_csv(f, delim_whitespace=True, 
                        names=['x', 'y', 'z'], 
                        header=None)
    pts['x'] = pts['x'].str.strip('(').astype(float)
    pts['y'] = pts['y'].astype(float)
    pts['z'] = pts['z'].str.strip(')').astype(float)
    pts = pts.to_numpy() + offset
    np.savetxt(f, pts, fmt='('+prec*ncoords+')') 
    # print(pts)

print("Offsetting: DONE!")