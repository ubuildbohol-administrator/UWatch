import edge_tts,asyncio,subprocess,sys
L=[l.strip().split('|') for l in open('vo_us.txt',encoding='utf8') if l.strip()]
async def one(v,r,p,s,o):
    async with SEM:
        for k in range(5):
            try:await edge_tts.Communicate(s,v,rate=r,pitch=p).save(o+'.mp3');break
            except Exception as e:
                if k==4:raise
                await asyncio.sleep(1+k)
    subprocess.run(['ffmpeg','-v','error','-y','-i',o+'.mp3','-af','silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse','-ar','48000','-ac','1',o+'.wav'],check=True)
SEM=asyncio.Semaphore(3)
async def main():
    J=[one('en-US-'+v+'Neural',r,'-2Hz',L[2][1],'aud/'+v) for v,r in dict(Christopher='+12%',Guy='+8%',Eric='+10%',Steffan='+10%',Roger='+8%',AndrewMultilingual='+10%',BrianMultilingual='+10%').items()]
    J=[one('en-US-ChristopherNeural','+16%','-2Hz',s,'vo_us/'+i) for i,s in L if len(sys.argv)<2 or i in sys.argv[1:]]
    await asyncio.gather(*J)
asyncio.run(main())
