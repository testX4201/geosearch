#!/bin/bash
# relaunch scan fleet after VM restart — run from repo dir
cd ~/repos/geosearch
(nohup python3 -u gpu_mmh5.py 77 > gpummh5_run5.log 2>&1 &)
for seed in 1000 2000 3000; do (nohup python3 -u gpu_mmh5.py $seed > mmh5_s${seed}_r2.log 2>&1 &); done
(nohup python3 -u gpu_rand.py > grandrun2.log 2>&1 &)
(nohup python3 -u gpu_cs9big.py > cs9big2.log 2>&1 &)
echo "fleet relaunched $(date -u)"
