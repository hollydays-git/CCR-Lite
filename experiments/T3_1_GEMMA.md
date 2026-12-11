# T3.1 transfer check on Gemma 2 2B Instruct

Follow the prospective [Llama protocol](T3_1_LLAMA.md) for all 300 development questions, using gemma2:2b-instruct-q4_K_M and the settings in configs/t3_1_gemma.json. Use the complete O/S procedure to measure transfer and allow later lazy-gate replay. Record the model digest before the first call. Report all outcomes.

Prospective environment amendment, before any scored Gemma calls: use kernel 7.0.0-44-generic and NVIDIA driver 620.73.04 on mains in performance mode. The Llama run used 7.0.0-43-generic and 595.99.02. Interpret cross-model timings with this difference in mind.
