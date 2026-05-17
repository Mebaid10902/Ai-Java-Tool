"""
Enhanced Fine-Tuning Script v2.0
LoRA fine-tuning for code analysis with smart model selection

Supports:
- Dev models (Phi-3, Gemma)
- Prod models (Llama 3.1, Qwen 2.5)
- Efficient LoRA training
- Dataset preparation from parsed code
"""

import os
import torch
from pathlib import Path
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
import logging
import json
from typing import List, Dict, Any

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# ============================================
# CONFIGURATION
# ============================================

APP_MODE = os.getenv("APP_MODE", "dev").lower()

# Model selection based on mode
if APP_MODE == "prod":
    # Production: Use Llama 3.1 8B (good balance)
    BASE_MODEL = os.getenv(
        "FINE_TUNE_BASE_MODEL",
        "meta-llama/Meta-Llama-3.1-8B-Instruct"
    )
else:
    # Dev: Use Phi-3 Mini (efficient)
    BASE_MODEL = os.getenv(
        "FINE_TUNE_BASE_MODEL",
        "microsoft/Phi-3-mini-4k-instruct"
    )

FINE_TUNE_DATA_DIR = os.getenv("FINE_TUNE_DATA_DIR", "projects")
OUTPUT_DIR = os.getenv("LORA_OUTPUT_DIR", "app/models/lora_adapter")

logger.info(f"[Fine-tune] Mode: {APP_MODE.upper()}")
logger.info(f"[Fine-tune] Base model: {BASE_MODEL}")
logger.info(f"[Fine-tune] Data directory: {FINE_TUNE_DATA_DIR}")
logger.info(f"[Fine-tune] Output directory: {OUTPUT_DIR}")


# ============================================
# DATA GATHERING
# ============================================

def gather_training_data(data_dir: str) -> List[Dict[str, str]]:
    """
    Gather training data from parsed projects.
    
    Creates instruction-following examples from:
    - Java code (with analysis)
    - Documentation
    - Configuration files
    
    Args:
        data_dir: Directory containing projects
    
    Returns:
        List of training examples
    """
    training_data = []
    
    logger.info(f"[Data] Scanning {data_dir} for training data...")
    
    for root, _, files in os.walk(data_dir):
        for file in files:
            path = os.path.join(root, file)
            
            try:
                # Java files - most important
                if file.endswith(".java"):
                    with open(path, "r", encoding="utf-8") as f:
                        content = f.read()
                        
                        # Create instruction-following example
                        training_data.append({
                            "instruction": "Analyze this Java code and identify its purpose, key methods, and potential issues.",
                            "input": content,
                            "output": f"This is a Java class. [Analysis would be added from parser output]"
                        })
                
                # Markdown docs
                elif file.endswith(".md"):
                    with open(path, "r", encoding="utf-8") as f:
                        content = f.read()
                        
                        if len(content) > 100:  # Skip very short files
                            training_data.append({
                                "instruction": "Summarize this documentation.",
                                "input": content[:2000],  # Limit length
                                "output": "This documentation covers..."
                            })
                
                # Config files
                elif file.endswith((".properties", ".yml", ".yaml", ".xml")):
                    with open(path, "r", encoding="utf-8") as f:
                        content = f.read()
                        
                        if len(content) > 50:
                            training_data.append({
                                "instruction": "Explain this configuration file.",
                                "input": content[:1000],
                                "output": "This configuration defines..."
                            })
                
            except Exception as e:
                logger.warning(f"[Data] Failed to read {path}: {e}")
    
    logger.info(f"[Data] Gathered {len(training_data)} training examples")
    
    return training_data


def gather_training_data_from_analysis(data_dir: str) -> List[Dict[str, str]]:
    """
    Gather training data from analysis outputs (better quality).
    
    Uses actual parser outputs to create high-quality examples.
    
    Args:
        data_dir: Directory containing analysis results
    
    Returns:
        List of training examples
    """
    training_data = []
    
    # Look for analysis outputs
    analysis_dir = os.path.join(data_dir, "analysis_results")
    
    if not os.path.exists(analysis_dir):
        logger.warning(f"[Data] Analysis directory not found: {analysis_dir}")
        return gather_training_data(data_dir)  # Fallback
    
    # Load Java analysis results
    java_analysis_path = os.path.join(analysis_dir, "java_analysis.json")
    if os.path.exists(java_analysis_path):
        with open(java_analysis_path, "r") as f:
            java_analysis = json.load(f)
            
            # Create examples from actual analysis
            for class_data in java_analysis.get("classes", [])[:100]:  # Limit
                training_data.append({
                    "instruction": f"Analyze this {class_data.get('element_type', 'class')} and describe its functionality.",
                    "input": class_data.get("code", ""),
                    "output": f"This is a {class_data.get('element_type')} named {class_data.get('name')}. "
                             f"It has {len(class_data.get('methods', []))} methods and "
                             f"complexity score of {class_data.get('cyclomatic_complexity', 0)}."
                })
    
    # Load log analysis results
    log_analysis_path = os.path.join(analysis_dir, "log_analysis.json")
    if os.path.exists(log_analysis_path):
        with open(log_analysis_path, "r") as f:
            log_analysis = json.load(f)
            
            # Create error analysis examples
            for error_pattern in log_analysis.get("error_patterns", [])[:50]:
                training_data.append({
                    "instruction": "Analyze this error pattern and suggest a fix.",
                    "input": f"Error: {error_pattern.get('pattern', '')}",
                    "output": f"This error occurs {error_pattern.get('count', 0)} times. "
                             f"Likely cause: [analysis]. Fix: [suggestion]."
                })
    
    logger.info(f"[Data] Gathered {len(training_data)} high-quality training examples from analysis")
    
    return training_data


def format_instruction_example(example: Dict[str, str]) -> str:
    """
    Format example in instruction-following format.
    
    Uses Alpaca-style formatting.
    
    Args:
        example: Dict with instruction, input, output
    
    Returns:
        Formatted string
    """
    if example.get("input"):
        return f"""### Instruction:
{example['instruction']}

### Input:
{example['input']}

### Response:
{example['output']}"""
    else:
        return f"""### Instruction:
{example['instruction']}

### Response:
{example['output']}"""


# ============================================
# FINE-TUNING
# ============================================

def fine_tune_model(use_analysis: bool = True):
    """
    Fine-tune model with LoRA.
    
    Args:
        use_analysis: Use high-quality analysis data (recommended)
    """
    
    logger.info("=" * 80)
    logger.info("[Fine-tune] Starting LoRA fine-tuning")
    logger.info("=" * 80)
    
    # ========================================
    # 1. Load Tokenizer
    # ========================================
    logger.info("[1/6] Loading tokenizer...")
    
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    
    # Set padding token
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
        tokenizer.pad_token_id = tokenizer.eos_token_id
    
    logger.info(f"  ✓ Tokenizer loaded: {tokenizer.__class__.__name__}")
    logger.info(f"  Vocab size: {len(tokenizer)}")
    
    # ========================================
    # 2. Load Base Model
    # ========================================
    logger.info("[2/6] Loading base model...")
    
    # Load in 4-bit for efficiency
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        load_in_4bit=True,
        torch_dtype=torch.float16,
        device_map="auto",
        trust_remote_code=True
    )
    
    # Prepare for LoRA
    model = prepare_model_for_kbit_training(model)
    
    logger.info(f"  ✓ Model loaded: {model.__class__.__name__}")
    logger.info(f"  Parameters: {model.num_parameters() / 1e9:.2f}B")
    
    # ========================================
    # 3. Configure LoRA
    # ========================================
    logger.info("[3/6] Configuring LoRA...")
    
    # LoRA configuration (optimized for code understanding)
    lora_config = LoraConfig(
        r=16,  # Rank (higher = more capacity, but slower)
        lora_alpha=32,  # Scaling factor
        target_modules=[
            "q_proj",
            "k_proj", 
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj"
        ],  # Target more modules for better quality
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM"
    )
    
    model = get_peft_model(model, lora_config)
    
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total_params = sum(p.numel() for p in model.parameters())
    
    logger.info(f"  ✓ LoRA configured")
    logger.info(f"  Trainable params: {trainable_params / 1e6:.2f}M ({100 * trainable_params / total_params:.2f}%)")
    
    # ========================================
    # 4. Prepare Dataset
    # ========================================
    logger.info("[4/6] Preparing dataset...")
    
    # Gather data
    if use_analysis:
        raw_data = gather_training_data_from_analysis(FINE_TUNE_DATA_DIR)
    else:
        raw_data = gather_training_data(FINE_TUNE_DATA_DIR)
    
    if not raw_data:
        logger.error("[Fine-tune] No training data found!")
        return
    
    # Format examples
    formatted_data = []
    for example in raw_data:
        text = format_instruction_example(example)
        formatted_data.append({"text": text})
    
    # Create dataset
    dataset = Dataset.from_list(formatted_data)
    
    logger.info(f"  ✓ Dataset created: {len(dataset)} examples")
    
    # Tokenize
    def tokenize_function(examples):
        return tokenizer(
            examples["text"],
            truncation=True,
            padding="max_length",
            max_length=512,  # Adjust based on model
            return_tensors="pt"
        )
    
    tokenized_dataset = dataset.map(
        tokenize_function,
        batched=True,
        remove_columns=dataset.column_names
    )
    
    logger.info(f"  ✓ Dataset tokenized")
    
    # ========================================
    # 5. Training Configuration
    # ========================================
    logger.info("[5/6] Configuring training...")
    
    # Training arguments (optimized for code tasks)
    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        
        # Batch sizes
        per_device_train_batch_size=1 if APP_MODE == "dev" else 2,
        gradient_accumulation_steps=8 if APP_MODE == "dev" else 4,
        
        # Epochs
        num_train_epochs=1 if APP_MODE == "dev" else 3,
        
        # Learning rate
        learning_rate=2e-4,
        lr_scheduler_type="cosine",
        warmup_ratio=0.1,
        
        # Optimization
        optim="paged_adamw_8bit",
        fp16=torch.cuda.is_available(),
        
        # Logging
        logging_steps=10,
        logging_dir=os.path.join(OUTPUT_DIR, "logs"),
        
        # Saving
        save_strategy="epoch",
        save_total_limit=2,
        
        # Evaluation
        evaluation_strategy="no",  # No eval set for now
        
        # Other
        report_to="none",
        remove_unused_columns=False,
    )
    
    logger.info(f"  ✓ Training configured")
    logger.info(f"  Epochs: {training_args.num_train_epochs}")
    logger.info(f"  Batch size: {training_args.per_device_train_batch_size}")
    logger.info(f"  Gradient accumulation: {training_args.gradient_accumulation_steps}")
    logger.info(f"  Learning rate: {training_args.learning_rate}")
    
    # ========================================
    # 6. Train!
    # ========================================
    logger.info("[6/6] Starting training...")
    
    # Data collator
    data_collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=False  # Causal LM, not masked LM
    )
    
    # Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_dataset,
        data_collator=data_collator,
    )
    
    # Train
    trainer.train()
    
    logger.info("  ✓ Training complete!")
    
    # ========================================
    # 7. Save
    # ========================================
    logger.info("[Save] Saving LoRA adapter...")
    
    # Save LoRA adapter
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    
    logger.info(f"  ✓ LoRA adapter saved to {OUTPUT_DIR}")
    
    logger.info("=" * 80)
    logger.info("[Fine-tune] ✓ LoRA fine-tuning completed successfully!")
    logger.info("=" * 80)
    
    # Print usage instructions
    logger.info("\nTo use the fine-tuned model:")
    logger.info(f"  1. Load base model: {BASE_MODEL}")
    logger.info(f"  2. Load LoRA adapter from: {OUTPUT_DIR}")
    logger.info(f"  3. Merge and use for inference")


# ============================================
# MAIN
# ============================================

if __name__ == "__main__":
    import sys
    
    print("""
╔════════════════════════════════════════════════════════════════════╗
║                                                                    ║
║            ENHANCED FINE-TUNING v2.0                               ║
║            LoRA Fine-tuning for Code Analysis                      ║
║                                                                    ║
╚════════════════════════════════════════════════════════════════════╝

Base Models:
  DEV:  microsoft/Phi-3-mini-4k-instruct (3.8B)
  PROD: meta-llama/Meta-Llama-3.1-8B-Instruct (8B)

Training Data:
  • Java code with analysis
  • Error patterns from logs
  • Documentation
  • Configuration files

LoRA Configuration:
  • Rank: 16
  • Alpha: 32
  • Target modules: q,k,v,o projections + MLP
  • 4-bit quantization for efficiency

Usage:
  # Dev mode (quick test)
  export APP_MODE=dev
  python fine_tune_v2.py
  
  # Prod mode (full training)
  export APP_MODE=prod
  python fine_tune_v2.py
  
  # Custom base model
  export FINE_TUNE_BASE_MODEL=meta-llama/Meta-Llama-3.1-70B-Instruct
  python fine_tune_v2.py
    """)
    
    # Check if should proceed
    if len(sys.argv) > 1 and sys.argv[1] == "--run":
        fine_tune_model(use_analysis=True)
    else:
        print("\nTo start fine-tuning, run:")
        print("  python fine_tune_v2.py --run")
        print("\nOr import and call fine_tune_model() from your code.")
