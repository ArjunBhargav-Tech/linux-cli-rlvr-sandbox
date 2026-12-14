import json
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoTokenizer
from trl import GRPOConfig, GRPOTrainer
from src.bash_agent import CLI_SYSTEM_PROMPT
from src.state_verifier import cli_grpo_reward_func

def load_cli_dataset(path: str) -> Dataset:
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            prompt = (
                f"{CLI_SYSTEM_PROMPT}\n\n"
                f"Objective: {item['goal']}\n"
                f"Working Directory: /srv/app\n"
                f"Begin diagnosing and repairing the system."
            )
            rows.append({"prompt": prompt, "task_meta": item})
    return Dataset.from_list(rows)

def main():
    model_id = "Qwen/Qwen2.5-Coder-3B-Instruct"
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    dataset = load_cli_dataset("data/tasks.jsonl")

    peft_config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        task_type="CAUSAL_LM",
    )

    args = GRPOConfig(
        output_dir="./checkpoints/qwen-linux-cli-rlvr",
        learning_rate=1e-5,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        num_generations=5,
        max_prompt_length=1024,
        max_completion_length=1024,
        beta=0.04,
        num_train_epochs=3,
        logging_steps=1,
        bf16=True,
    )

    def reward_wrapper(prompts, completions, **kwargs):
        return cli_grpo_reward_func(completions, kwargs.get("task_meta", []))

    trainer = GRPOTrainer(
        model=model_id,
        reward_funcs=reward_wrapper,
        args=args,
        train_dataset=dataset,
        peft_config=peft_config,
    )
    trainer.train()
    trainer.save_model("./checkpoints/qwen-linux-cli-rlvr-final")

if __name__ == "__main__":
    main()
