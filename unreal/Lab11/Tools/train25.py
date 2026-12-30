"""On-policy clipped PPO for one discrete whole-body response per episode."""
import torch
from torch import nn
from torch.distributions import Categorical
from autonomy25 import Autonomous,WEIGHTS,policy,run,json,REPORT,np


def train(factory=Autonomous,weights=WEIGHTS,first=31000,batches=32,report="training25.json"):
    torch.set_num_threads(1)
    torch.manual_seed(25)
    actor=nn.Sequential(nn.Linear(6,32),nn.Tanh(),nn.Linear(32,8))
    critic=nn.Sequential(nn.Linear(6,32),nn.Tanh(),nn.Linear(32,1))
    opt=torch.optim.Adam(list(actor.parameters())+list(critic.parameters()),lr=.004)
    e=factory()
    legs=policy(33)
    log=[]
    for batch in range(batches):
        samples=[]
        def decide(x):
            with torch.no_grad():
                state=torch.tensor(x,dtype=torch.float32)
                dist=Categorical(logits=actor(state))
                act=dist.sample()
                samples.append((state,act,dist.log_prob(act)))
                return int(act)
        rewards=[]
        for j in range(64):
            seed=first+64*batch+j
            r=run(e,legs,seed,decide)
            if e.features is not None:
                rewards.append({1:1.,2:.2,-1:-1.}[r['status']]-.003*r['peak'])
        x,a,old=map(torch.stack,zip(*samples))
        returns=torch.tensor(rewards)
        adv=returns-critic(x).squeeze(-1).detach()
        adv=(adv-adv.mean())/(adv.std()+1e-6)
        for _ in range(5):
            d=Categorical(logits=actor(x))
            ratio=(d.log_prob(a)-old).exp()
            loss=-torch.minimum(ratio*adv,ratio.clamp(.8,1.2)*adv).mean()
            loss+=.5*(critic(x).squeeze(-1)-returns).square().mean()-.025*d.entropy().mean()
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(actor.parameters(),.5)
            opt.step()
        log.append(dict(batch=batch,count=len(samples),mean=float(returns.mean())))
        print(log[-1],flush=True)
    weights.write_text(json.dumps([p.detach().tolist() for p in actor.parameters()]))
    (REPORT/report).write_text(json.dumps(log,indent=2))


if __name__=='__main__':
    train()
