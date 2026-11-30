import torch, time, sys, numpy as np, scipy.io.wavfile as w
from transformers import AutoProcessor, MusicgenForConditionalGeneration
torch.manual_seed(7); torch.set_num_threads(4)
M=sys.argv[1]; out=sys.argv[2]
p=AutoProcessor.from_pretrained(M); m=MusicgenForConditionalGeneration.from_pretrained(M)
sr=m.config.audio_encoder.sampling_rate
prompt="upbeat festive Southeast Asian tribal celebration music, energetic bamboo percussion, gongs, sape lute melody, modern dance beat, joyful fashion runway, 120 bpm"
t=time.time()
full=m.generate(**p(text=[prompt],padding=True,return_tensors="pt"),do_sample=True,guidance_scale=3.5,max_new_tokens=1500)[0,0].numpy()
print("first",len(full)/sr,time.time()-t,flush=True)
while len(full)/sr<92:
    tail=full[-sr*10:]
    b=m.generate(**p(audio=tail,sampling_rate=sr,text=[prompt],padding=True,return_tensors="pt"),do_sample=True,guidance_scale=3.5,max_new_tokens=1500)[0,0].numpy()
    full=np.concatenate([full,b[len(tail):]])
    print(len(full)/sr,time.time()-t,flush=True)
    w.write(out,sr,(full/np.abs(full).max()*0.9*32767).astype(np.int16))
