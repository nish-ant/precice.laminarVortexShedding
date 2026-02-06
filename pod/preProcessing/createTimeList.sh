#!/bin/bash
#----------------------------------------------------------------------------
# Bash script to create time list in given range of snapshots and time step
# USAGE: The script takes 2 arguments
#    $ ./createTimeList.sh <snapshots-source-directory> <output-timelist>
# Created By  : Nishant Kumar
# Created Date: 21/05/2022
# ---------------------------------------------------------------------------
#- Input
tStart=150
tEnd=200
#- NOTE: nSkip=0,1 --> No skipping
nSkip=1

#- Parse arguments
snapsDIR=$1
timeList=$2

#- Logging
echo -e "\n"
echo "####### createTimeList ######"
echo "tStart:" $tStart
echo "tEnd:" $tEnd
echo "nSkip:" $nSkip
echo "snapsDIR:" $snapsDIR
echo "timeList:" $timeList

#- Set locale 
#- SEE: https://stackoverflow.com/a/28238855/7473705
LC_NUMERIC=en_US.UTF-8

#- Generate list of times
/usr/bin/ls -A -1v $snapsDIR | grep -E '^[0-9.]+$' | LC_ALL=C sort -g \
    > $timeList 2>&1

#- Find lines corresponding to time range
#- See: https://stackoverflow.com/a/47541176/7473705
lineNumStart="$(grep -n -m 1 $tStart $timeList | cut -d: -f1)"
lineNumEnd="$(grep -n -m 1 $tEnd $timeList | cut -d: -f1)"

#- Trim to time range
#- SEE: https://stackoverflow.com/a/2237656/7473705
sed -i -n "${lineNumStart},${lineNumEnd}p" $timeList

#- Skip lines
#- SEE: https://superuser.com/a/396557/1140702
if [ "$nSkip" -gt 0 ]; then
    sed -i -n "1~${nSkip}p" $timeList
fi