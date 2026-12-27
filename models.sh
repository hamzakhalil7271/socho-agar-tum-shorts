#!/bin/bash
# models.sh [all|depth] : downloads the open models (fixed versions, checked)
set -e; mkdir -p models; H=https://huggingface.co
g(){ [ -f "models/$1" ] && echo "$3  models/$1" | sha256sum -c --quiet 2>/dev/null && return; curl -sfL --retry 6 --retry-delay 10 --retry-all-errors -o "models/$1" "$H/$2"; echo "$3  models/$1" | sha256sum -c --quiet; }
g depth.onnx onnx-community/depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model.onnx afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c
[ "$1" = depth ] && exit
g k.gguf unsloth/FLUX.2-klein-4B-GGUF/resolve/a09d5bb51ac4000ccd9643d10e9db3ed14200508/flux-2-klein-4b-Q4_K_M.gguf 0b25d143c8469b342bc5af3bce92b783bf6b0636d285f7b2f75e38af63af9a15
g q.gguf unsloth/Qwen3-4B-GGUF/resolve/22c9fc8a8c7700b76a1789366280a6a5a1ad1120/Qwen3-4B-Q4_K_M.gguf f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a
g vae.safetensors Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5
