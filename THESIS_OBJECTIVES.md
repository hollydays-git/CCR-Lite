# Thesis Aim and Objectives

Date: 9 November 2026

## Aim

The aim of this thesis is to develop and experimentally evaluate CCR-Lite, a system for verifying the answers of small local language models in a separate context, to identify the conditions under which verification improves accuracy, and to assess the trade-off between answer accuracy, execution time, and energy consumption across several small local language models.

A separate context is defined as a new request to the model containing the question, the proposed answer, and the verification instructions, without the history used to produce the initial answer.

## Main Research Question

Under what conditions does verification in a separate context improve the accuracy of small local language models compared with answering without verification, and what additional execution time and energy consumption does it require?

## Working Hypothesis

Verifying every answer with the same model does not guarantee an improvement in accuracy, because the verifier can both correct errors and change correct answers into incorrect ones. Accepting a correction only when verification calls with different option arrangements agree may reduce harmful changes and improve overall accuracy.

## Objectives

1. Implement and document answer generation without verification and answer verification in a separate context.
2. Investigate how option labels, option positions, verification instructions, and the presence of a proposed answer influence the verifier's decisions.
3. Develop a correction acceptance rule based on agreement between verification calls using different presentations of the same question.
4. Develop the method using development data and evaluate it on a separate held-out test set that is not used for method selection.
5. Assess whether the findings apply across several local language models.
6. Compare the methods in terms of accuracy, the numbers of repaired and damaged answers, the number of model calls, execution time, and energy consumption.
7. Estimate electricity-related greenhouse gas emissions in CO2-equivalent as a secondary analysis, using documented carbon-intensity factors for the experimental location.
8. Identify the method's limitations and formulate recommendations for its use.

## Success Criterion

The primary success criterion is an improvement in CCR-Lite accuracy over the baseline without verification on an independent held-out test set. The correction acceptance rule and the statistical evaluation procedure will be fixed before the final experiment.

For binary-choice questions, a positive change in accuracy occurs when the number of repaired errors exceeds the number of initially correct answers made incorrect. Additional execution time and energy consumption will be evaluated separately: an improvement in accuracy does not, by itself, establish an improvement in efficiency.

The absence of a confirmed improvement is also a valid research outcome if the experiment establishes the method's limitations and identifies conditions under which additional verification is not justified.

## Energy and Efficiency Evaluation

Energy consumption is included in the research scope. Evaluate the trade-off between answer accuracy, execution time, and energy consumption across several small local language models, comparing generation without verification, always-on verification, and verification with a consistency-based correction rule.

Distinguish hardware-based energy measurements from estimates and document which system components are covered. Include the computational cost of all stages required by each method, including inference performed by the Ollama service rather than only the Python client.

As a secondary analysis, estimate electricity-related greenhouse gas emissions in CO2-equivalent using documented electricity carbon-intensity factors for the experimental location and reporting their source and reference period. This estimate does not represent the full lifecycle footprint of the hardware.

Before the main experiments, check the available hardware telemetry and conduct a measurement pilot on development data. Fix the measurement boundaries, model-loading and warm-up policy, background-load conditions, and repetition procedure before final evaluation. The measurement tool and its supported hardware coverage remain to be established; no energy measurements or emissions results are claimed at this stage.
