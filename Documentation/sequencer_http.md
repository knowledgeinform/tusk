# Params - Discussion

## Order of Operations

1. /start
   1. takes 5-10min to actually start sequencing 
2. /status - until completion of run
   1. returns all sequencers connected to orin
3. /basecall --> out.fastq file gets consumed by mytax

## /start - use what is in the example cmd

1. --host
2. --port
3. --api-token
4. --client-cert-chain
5. --client-key
6. --verbose
7. **--sample-id**
8. **--experiment-group**
9. **--position**
   1.  serial number for sequencer 
10. **--experiment-duration**
    1.  units : hr
    2.  leave as 1hr for demo
11. **--kit**
    1.  specific to what Hayley wants
    2.  set once in config file 
    3.  get list for verification
12. **--basecalling**
    1.  keep as false, doesn't work
13. **--pod5**
    1.  always true
14. **--bam**
    1.  always false 

location of data for a run = /data/[experiment-group]/[sample-id]/[timestamp]/pod5[_pass] --> --input for /basecall


minute.local 5870

orin static ip: 192.168.55.1 or 192.168.1.33


## /basecall

1. --output
   1. needs to change 
2. --input
   1. where pod5 files are
3. --fastq
   1. always true for now
4. --pod5
   1. same
5. kit-name
   1. get from Hayley
6. --model-path
   1. keep "fast", check with Hayley 
   2. fast, hac, sqp
7. --device
   1. "cuda"
8. --recursive
   1. "true"
9. --compress
   1.  "true"


mytax frontend - port 8080
mytax backend - port 7689
flask - port 5870
