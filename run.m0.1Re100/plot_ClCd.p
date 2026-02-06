#!/usr/bin/gnuplot
# set term postscript eps size 1024, 720 color blacktext "Helvetica" 24
set term png size 1024,700

parentDIR="/scratch/nkumar001/OpenFOAM/rom4wt-local/precice.laminarVortexShedding/run.m0.1Re100"
datFile=parentDIR."/postProcessing/forceCoeffs/0/forceCoeffs.dat"

outDIR="/scratch/nkumar001/OpenFOAM/rom4wt-local/precice.laminarVortexShedding/run.m0.1Re100"
set output outDIR."/postProcessing/plot_ClCd.run.m0.1Re100.png"
set datafile commentschar '# '

set autoscale
unset log
unset label

set xtic auto
set ytic auto
unset title

set xlabel "Time [s]"
set ylabel "Coefficients"

set yrange [-0.5:2.0]

set style line 1 \
    linecolor rgb '#dd181f' \
    linetype 1 linewidth 2
set style line 2 \
    linecolor rgb '#0060ad' \
    linetype 1 linewidth 2

plot datFile using 1:3 title "C_D" with lines linestyle 1, \
     ''      using 1:4 title "C_L" with lines linestyle 2
