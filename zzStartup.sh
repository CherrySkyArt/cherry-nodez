LinnyLynn1 -> 1500 @ 0.75

-
- BAD 48059886
- BAD 
	host=97910, 
	ip=180.70.178.129m 
	istance=48609242 
	Machine ID=19492- korea
		---
	Instance ID: 49213840
	Host: 78432
	Machine ID: 43318
	IP 		70.69.192.6 - CANADA
		---
	Instance ID: 50160823
	Host: 124072
	Machine ID: 46392
	IP		175.155.64.149	 - JAPAN
	Instance ID: 50160823
		---
	Host: 124072
	Machine ID: 46392
	IP		175.155.64.149	 - JAPAN
		--- 
	HOST: 135676
	IP: 175.155.64.181 -- JAPAN
	    ---
	HOST: 402342
	IP: 137.175.22.196 -- USA
	   ---
	HOST: 169171
	IP: 116.101.122.173 -- VIETNAM
	   ---
   
	
https://github.com/Pixelailabs/ComfyUI-H3-FaceFix-PixelAILabs
https://github.com/ylchen333/ComfyUI-VOSR2.git
aria2c $ARIA2_OPTS -o ./minimax/Minimax-h3_Singularity_ref2va_v2_int8.safetensors "https://huggingface.co/WarmBloodAban/Minimax-h3_Singularity/resolve/main/Minimax-h3_Singularity_ref2va_v2_pruned_int8.safetensors"

	
++++   MINI MAXX  ++++

&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&
&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&
&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&



cd /workspace/ComfyUI/custom_nodes/ &&


git clone https://github.com/kijai/ComfyUI-SolAttn_triton &&
git clone https://github.com/xmarre/ComfyUI-Spectrum-MiniMax-H3 &&
git clone https://github.com/Brodski/bski-frontend-comfyui &&
git clone https://github.com/CherrySkyArt/cherry-nodez-queue-manager &&
git clone https://github.com/CherrySkyArt/cherryskyart_comfyui_nodes &&
git clone https://github.com/CherrySkyArt/text_editor_minimax &&
git clone https://github.com/crystian/ComfyUI-Crystools &&
git clone https://github.com/StableLlama/ComfyUI-basic_data_handling.git &&
git clone https://github.com/munkyfoot/ComfyUI-TextOverlay.git &&
git clone https://github.com/chrisgoringe/cg-use-everywhere.git &&
git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git &&
git clone https://github.com/1038lab/ComfyUI-RMBG.git  && cd ComfyUI-RMBG && git checkout 7721a74afe380830e6506bac1c5f77d0c6d863ba && cd .. &&
git clone https://github.com/yolain/ComfyUI-Easy-Use.git &&
git clone https://github.com/chflame163/ComfyUI_LayerStyle.git &&
git clone https://github.com/kijai/ComfyUI-KJNodes.git &&
git clone https://github.com/rgthree/rgthree-comfy.git &&
git clone https://github.com/LAOGOU-666/Comfyui-Memory_Cleanup.git &&
git clone https://github.com/geroldmeisinger/ComfyUI-outputlists-combiner.git &&
git clone https://github.com/Comfy-Org/Nvidia_RTX_Nodes_ComfyUI &&
git clone https://github.com/ClownsharkBatwing/RES4LYF  &&
git clone https://github.com/o-l-l-i/ComfyUI-Olm-DragCrop &&

git clone https://github.com/diodiogod/TTS-Audio-Suite.git &&
git clone https://github.com/christian-byrne/audio-separation-nodes-comfyui.git &&

wait 

cd /workspace/ComfyUI/custom_nodes &&
for dir in */; do
    req="${dir}requirements.txt"
    if [ -f "$req" ]; then
        echo "Installing requirements for $dir"
        pip install -r "$req"
    else
        echo "No requirements.txt for $dir — skipping"
    fi
done



ARIA2_OPTS="-c -x 8 -s 8 -k 1M --file-allocation=none"
sudo apt update && sudo apt install -y aria2  &&

cd /workspace/ComfyUI/models &&


cd vae
aria2c $ARIA2_OPTS -o ./minimax/minimax_h3_video_vae_fp16.safetensors "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_video_vae_fp16.safetensors" &
aria2c $ARIA2_OPTS -o ./minimax/minimax_h3_audio_vae_fp32.safetensors "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_audio_vae_fp32.safetensors" &

cd ../text_encoders
aria2c $ARIA2_OPTS -o ./minimax/qwen3vl_32b_minimax_h3_nvfp4_awq---16gb.safetensors "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors" &


cd ../diffusion_models
aria2c $ARIA2_OPTS -o ./minimax/NSFW---10Eros_Max_raw_v1.0_ref2va_int8--19gb.safetensors "https://huggingface.co/TenStrip/10Eros-Max/resolve/main/10Eros_Max_raw_v1.0_ref2va_int8.safetensors" & 

cd ../loras
aria2c $ARIA2_OPTS -o boobs---breastplayjiggle_h3_v2_TWO.safetensors	 		 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/boobs---breastplayjiggle_h3_v2_TWO.safetensors" &
aria2c $ARIA2_OPTS -o cum---HMCumshot_V2--300mb.safetensors          	 		 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/cum---HMCumshot_V2--300mb.safetensors" &  
aria2c $ARIA2_OPTS -o cum---cum_merge_e995_r8--40mb.safetensors  				 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/cum---cum_merge_e995_r8--40mb.safetensors" &
aria2c $ARIA2_OPTS -o nsfw---doggy--MMH3_NSFW_Doggystyle_Sex_3354622_epoch_20.safetensors	 		 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/nsfw---doggy--MMH3_NSFW_Doggystyle_Sex_3354622_epoch_20.safetensors" &
aria2c $ARIA2_OPTS -o VBVR_H3_attn_only.safetensors             	 		 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/VBVR_H3_attn_only.safetensors" &
aria2c $ARIA2_OPTS -o pussy---SynthPussy_MinimaxH3_v1.safetensors 	 		 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/pussy---SynthPussy_MinimaxH3_v1.safetensors" &


aria2c $ARIA2_OPTS -o nsfw---paid__h3_Better_NSFW_Motion_V1.safetensors 	 		 "https://huggingface.co/DasCaptain/nsfw_models/blob/main/nsfw---paid__h3_Better_NSFW_Motion_V1.safetensors" &
aria2c $ARIA2_OPTS -o motion---mvmt_h3_lora_v1_500.safetensors 	 		 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/motion---mvmt_h3_lora_v1_500.safetensors" &



aria2c $ARIA2_OPTS -o boobs---H3_slop_bounce.safetensors	                 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/boobs---H3_slop_bounce.safetensors" &
aria2c $ARIA2_OPTS -o boobs---MiniMax3_Boob%20Physics_v1.safetensors	  	 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/boobs---MiniMax3_Boob%20Physics_v1.safetensors" &
aria2c $ARIA2_OPTS -o boobs---bounceV07-000230_Intense---500mb.safetensors	 "https://huggingface.co/DasCaptain/nsfw_models/resolve/main/boobs---bounceV07-000230_Intense---500mb.safetensors" &
aria2c $ARIA2_OPTS -o drbaph----minimax_h3_turbo_v4_step600_ema_pruned_comfyui.safetensors.safetensors "https://huggingface.co/drbaph/MiniMax-H3-Turbo-Lora-ComfyUI/resolve/main/minimax_h3_turbo_v4_step600_ema_pruned_comfyui.safetensors" &

cd ../diffusion_models 
aria2c $ARIA2_OPTS -o ./minimax/minimax_h3_ref2va_pruned_int8_convrot---21gb.safetensors "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors" &



https://modelscope.ai/models/Comfy-Org/MiniMax-H3/resolve/master/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors



BETA & vanilla
aria2c $ARIA2_OPTS -o ./minimax/10Eros_Max_h3_hybrid_beta5_int8---21gb.safetensors "https://huggingface.co/TenStrip/10Eros-Max/resolve/main/10Eros_Max_h3_hybrid_beta5_int8.safetensors" & 
aria2c $ARIA2_OPTS -o /minimax/minimax_h3_ref2va_pruned_int8_convrot.safetensors "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors"



##############################################################################################################
##############################################################################################################
## INPAINT
##############################################################################################################
wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/cyberrealisticPony_v140.safetensors
wget 


#
#
# wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/nsfw---HMNSFW_AIO_V2.safetensors &
# wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/nsfw---MysticXXX_MMH3-V2.safetensors &
# wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/nsfw---pussy_HMInnie_v1_e50.safetensors &
# wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/AfterMidnight_ref2va_h3_sexytime_rank64-v1.2----1gb.safetensors &



# hugging V
# aria2c $ARIA2_OPTS -o minimax_h3_ref2va_pruned_int8_convrot.safetensors "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors" &
# [fp8] aria2c $ARIA2_OPTS -o minimax_h3_ref2va_pruned_fp8_scaled.safetensors "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_ref2va_pruned_fp8_scaled.safetensors" &
# [fp8] aria2c $ARIA2_OPTS -o minimax_h3_ref2va_pruned_fp8_scaled_MSCOPE.safetensors "https://modelscope.cn/models/Comfy-Org/MiniMax-H3/resolve/master/diffusion_models/minimax_h3_ref2va_pruned_fp8_scaled.safetensors" 
# [fp8] aria2c $ARIA2_OPTS -o minimax_h3_fl2va_pruned_fp8_scaled.safetensors "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/diffusion_models/minimax_h3_fl2va_pruned_fp8_scaled.safetensors" &




























--------------------------------------------------------------
--------------------------------------------------------------
--------------------------------------------------------------

    K R E A 2

cd ComfyUI/models/diffusion_models/

wget https://huggingface.co/Comfy-Org/Krea-2/resolve/main/diffusion_models/krea2_raw_int8_convrot.safetensors &

cd ../loras/
wget https://huggingface.co/Comfy-Org/Krea-2/resolve/main/loras/krea2_turbo_lora_rank_64_bf16.safetensors &

cd ../vae
wget https://huggingface.co/martineux/altkreas/resolve/main/krea2RealVae_v10.safetensors &

cd ../text_encoders/
wget https://huggingface.co/Comfy-Org/Krea-2/resolve/main/text_encoders/qwen3vl_4b_bf16.safetensors &

cd /workspace/ComfyUI/models/
mkdir ultralytics
mkdir ultralytics/bbox
cd ./ultralytics/bbox
wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/Eyeful_v2-Paired.pt &
	
cd /workspace/ComfyUI/custom_nodes/
git clone https://github.com/Brodski/bski-frontend-comfyui &
git clone https://github.com/CherrySkyArt/cherry-nodez-queue-manager &
git clone https://github.com/CherrySkyArt/text_editor_minimax &
git clone https://github.com/CherrySkyArt/cherryskyart_comfyui_nodes
	
--------
cd /workspace/ComfyUI/models/loras/
wget https://huggingface.co/conradlocke/krea2-identity-edit/resolve/main/krea2_identity_edit_v2.safetensors  &
wget https://huggingface.co/conradlocke/krea2-identity-edit/resolve/main/krea2_general_edit_v2.safetensors &
wget https://huggingface.co/conradlocke/krea2-identity-edit/resolve/main/krea2_identity_edit_v1_2.safetensors 


cd /workspace/ComfyUI/custom_nodes/
git clone https://github.com/lbouaraba/comfyui-krea2edit.git


https://huggingface.co/DasCaptain/nsfw_models/resolve/main/Eyeful_v2-Paired.pt?download=true



-----------------------------------
-----------------------------------
-----------------------------------
-----------------------------------
	
	
	
SDXL Pony
cd controlnet/ & \
wget https://huggingface.co/xinsir/controlnet-union-sdxl-1.0/resolve/main/diffusion_pytorch_model_promax.safetensors & \

cd ../checkpoints/ & \
wget https://huggingface.co/Drditone/safetensors/resolve/main/boleromixPony_v150VAE.safetensors & \

cd ../loras/ / & \
wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/detailed_notrigger.safetensors & \
wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/Nipple%20Size%20Slider_alpha1.0_rank4_noxattn_last.safetensors & \
wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/Round_Breasts_XL_XV7-000038.safetensors & \
wget https://huggingface.co/DasCaptain/nsfw_models/resolve/main/Waist%20slider%20Pony2_alpha16.0_rank32_full_last.safetensors



Can you make this guy have messy wavy green, white face make up, heavy black guy make up, and red lip stick smeared up his cheeks

Can you make him wear a feminine white nurse gown on top of his hoodie. the nurse gown is buttoned up, it has a chest pocket with a pen, and a collar, the collar is thick and has a pink trim

Can you make it a full body image? and make so his bare ankles are visible and he's wearing white sneakers with blacks socks visible. The gown is buttoned and he has a white belt over his waist

Can you make it so the hoodie's hood is present