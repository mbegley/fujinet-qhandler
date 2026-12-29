# Offline sample measurements

First paths cycle and next OPEN. Steps/cycles exclude intercepted SIOV. Last column counts calls/data bytes. Whole windows excludes installation. No timing credit for simulated transport.

## ROM CIO replay

| Path | base | A | C | D | same | fast | Bus |
|---|---|---|---|---|---|---|---|
| first | 3389/11004 | 3389/10973 | 3389/10949 | 3421/11146 | 3421/11146 | 3421/11241 | 5/239 |
| stage | 325/1023 | 325/1022 | 325/1023 | 331/1058 | 331/1058 | 329/1046 | 0/0 |
| submit | 6154/21254 | 6154/21187 | 6154/21232 | 6488/23183 | 6488/23183 | 6386/22627 | 2/153 |
| cold | 694/2261 | 694/2241 | 746/2366 | 756/2424 | 742/2396 | 732/2342 | 1/256 |
| hot | 352/1141 | 352/1135 | 352/1140 | 362/1197 | 362/1197 | 352/1136 | 0/0 |
| META | 1145/3688 | 1145/3672 | 1145/3666 | 1167/3799 | 1167/3799 | 1165/3843 | 2/103 |
| scalar | 864/2845 | 864/2823 | 916/2949 | 940/3093 | 926/3066 | 906/2951 | 1/256 |
| resume | 39494/144088 | 39494/142405 | 39598/144295 | 42590/161059 | 42562/161004 | 39572/142780 | 2/512 |
| NAV | 1144/3697 | 1144/3682 | 1144/3675 | 1166/3811 | 1166/3811 | 1164/3854 | 2/100 |
| INPUT | 831/2753 | 831/2729 | 883/2857 | 905/2986 | 891/2959 | 871/2844 | 1/256 |
| CONFIG | 1075/3443 | 1075/3428 | 1075/3421 | 1091/3518 | 1091/3518 | 1089/3562 | 2/103 |
| async | 1557/5302 | 1557/5286 | 1557/5291 | 1629/5716 | 1629/5716 | 1609/5615 | 1/41 |
| WAIT | 1108/3609 | 1108/3592 | 1108/3587 | 1138/3746 | 1138/3746 | 1136/3790 | 2/96 |
| STATUS | 635/1994 | 635/1988 | 635/1983 | 644/2042 | 644/2042 | 642/2067 | 1/64 |
| result | 963/3232 | 963/3202 | 1015/3335 | 1047/3521 | 1033/3494 | 1003/3318 | 1/256 |
| CLOSE | 945/3042 | 945/3028 | 945/3020 | 961/3117 | 961/3117 | 961/3173 | 2/96 |
| next | 1168/3739 | 1168/3726 | 1168/3717 | 1186/3827 | 1186/3827 | 1186/3883 | 2/103 |
| XIO 63 | 285/861 | 285/859 | 285/861 | 287/873 | 287/873 | 285/861 | 0/0 |
| first window GET | 712/2317 | 712/2296 | 764/2423 | 776/2491 | 762/2464 | 750/2399 | 1/256 |
| whole windows | 308945/1001321 | 308945/995628 | 314665/1010094 | 321545/1050600 | 320005/1047538 | 316937/1037018 | 369/41290 |

## Linked resident SHA-256 and boundaries

Each resident includes 913 bytes of state. The listing starts at $4000. Offsets and lengths below use hexadecimal and decimal respectively.

```
Resident 6904 reserved 6912 fixups 1076 loader including payload 9661
base code 5991 resident sha256 5eebea26831c4a008a2cc264a19886ef126a38c3c89d18b626525e3b48a86cef
0000 vectors 179
00b3 open 355
0216 close 86
026c special 156
0308 dispatch 172
03b4 writeCommand 127
0433 rawStart 135
04ba tell 198
0580 chunk 87
05d7 pendingInput 59
0612 bind 175
06c1 note 124
073d navigate 340
0891 inspect 127
0910 descriptor 135
0997 selection 448
0b57 park 81
0ba8 put 240
0c98 binary 107
0d03 submit 150
0d99 execute 239
0e88 publish 89
0ee1 get 509
10de restoreIdentity 335
122d status 201
12f6 select 107
1361 acceptHeader 203
142c request 213
1501 poll 172
15ad fetch 225
168e readreply 165
1733 finishRequest 52
1767 storage 24
177f parked 128
17ff rawPark 125
187c active 1
187d contexts 256
197d dbname 16
198d identity 43
19b8 reply 64
19f8 frame 256
shared exits 27 redirected 37
Resident 6793 reserved 6912 fixups 1039 loader including payload 9476
A code 5880 resident sha256 b0dbbf467cb706350d0078603b201ccec3e02057728b284c93db16ffa9de71bd
Resident 6876 reserved 6912 fixups 1065 loader including payload 9611
C code 5963 resident sha256 a9213bc4666e4e7cbc7d54200496efb5f16cb918dd4ec200d765173066dacae3
leaf helpers 14
Resident 6726 reserved 6912 fixups 1026 loader including payload 9383
leaf code 5813 resident sha256 dfc24092e8fda9ab35fd4c965d4bffded8abbd650552e97c7235903b4eb29590
Resident 6666 reserved 6912 fixups 1015 loader including payload 9301
local code 5753 resident sha256 6086d53a2553e412e98f78544d5a774800d6f357f912e6c27cf41fa221fa7541
Resident 6646 reserved 6656 fixups 1009 loader including payload 9269
same code 5733 resident sha256 1b6a1e1f8cf660416b51e01b38736b968b5e88ef5ff31dca44382943a7e010a3
Resident 6638 reserved 6656 fixups 1004 loader including payload 9251
D code 5725 resident sha256 070921101aa28efd999e07ad8a602436bbd995acf64fed3845443ad1b7ad7c1d
Resident 6654 reserved 6656 fixups 1010 loader including payload 9279
fast code 5741 resident sha256 ede7882192c25884e8435d98d36297396fb88658c2833d894cc6f12e1dcddbbd
```
