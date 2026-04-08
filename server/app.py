from __future__ import annotations

import os
import random
from typing import Optional

import uvicorn
from fastapi import FastAPI, Body
from pydantic import BaseModel

from models import Action, StepResponse, TaskType
from server.environment import IncidentReviewEnv

class ResetRequest(BaseModel):
    task: str = "alert_triage"
    max_steps: int | None = None
    seed: int | None = None

app = FastAPI(title="incident-review-env", version="1.0.0")
ENV = IncidentReviewEnv()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/reset")
def reset(request: ResetRequest | None = Body(default=None)):
    global ENV
    request = request or ResetRequest()
    if request.seed is not None or request.max_steps is not None:
        seed = request.seed if request.seed is not None else random.SystemRandom().randint(0, 2**31 - 1)
        ENV = IncidentReviewEnv(
            seed=seed,
            max_steps=request.max_steps if request.max_steps is not None else ENV.max_steps,
        )
    observation = ENV.reset(task=request.task)
    reward = ENV.last_reward
    return StepResponse(observation=observation, reward=reward, done=False, info={"task": observation.task})


@app.post("/step")
def step(action: Action) -> StepResponse:
    observation, reward, done, info = ENV.step(action)
    return StepResponse(observation=observation, reward=reward, done=done, info=info)


@app.get("/state")
def state() -> dict:
    return ENV.state().model_dump()


def main() -> None:
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "7860"))
    uvicorn.run("server.app:app", host=host, port=port)


if __name__ == "__main__":
    main()
