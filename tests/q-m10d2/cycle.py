import time
from sql_rebuild import TABLE
from sql_advanced import rebuild,table,column,plan,run

def cycle(port,n):
    def shape(flag):
        return table(TABLE,[column('id'),column('v','BLOB',required=flag),column('other','TEXT')],primary=['id'])
    for i in range(n):
        start=time.time_ns()
        job=rebuild(shape(bool(i%2)),shape(not i%2))
        result=run(port,plan(port,job,'side'),'complete')
        print('job rebuild',i,start,time.time_ns(),result['state'],flush=True)
