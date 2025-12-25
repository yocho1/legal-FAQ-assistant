# 🏛️ Google Colab Training Guide - Legal FAQ Assistant

**Train your legal domain model on Google Colab with free GPU**

---

## ⚡ Quick Start (5 minutes)

### 1. **Open Colab Notebook**

- Go to: https://colab.research.google.com
- Upload `Colab_Legal_FAQ_Training.ipynb` from your project
- Or open the notebook directly from the repo

### 2. **Select GPU**

```
Menu → Runtime → Change runtime type → GPU (T4 or A100)
```

### 3. **Prepare Data**

Create `legal_data.jsonl` in Google Drive:

```jsonl
{"instruction": "What is an NDA?", "input": "", "output": "An NDA is..."}
{"instruction": "What is IP?", "input": "", "output": "IP includes..."}
```

### 4. **Add HuggingFace Token**

- Get token: https://huggingface.co/settings/tokens
- In Colab: Secrets (🔑) → Add new secret → `HF_TOKEN`

### 5. **Run All Cells**

```
Runtime → Run all
```

---

## 📋 What Each Cell Does

| #    | Step                  | Time      | What Happens                        |
| ---- | --------------------- | --------- | ----------------------------------- |
| 1️⃣   | Mount Google Drive    | 1 min     | Access your data & save checkpoints |
| 2️⃣   | Install Dependencies  | 3 min     | Install unsloth, transformers, etc. |
| 3️⃣   | Clone Repository      | 1 min     | Get the secure data pipeline code   |
| 4️⃣   | Configure Environment | 1 min     | Set encryption keys & paths         |
| 5️⃣   | Load Data             | 1 min     | Read JSONL from Google Drive        |
| 6️⃣   | Prepare Dataset       | 2 min     | Format & tokenize for training      |
| 7️⃣   | Configure LoRA        | 1 min     | Set hyperparameters                 |
| 8️⃣   | Load Model            | 5 min     | Download Mistral/Llama with 4-bit   |
| 9️⃣   | Train Model           | 20-45 min | Fine-tune with Unsloth              |
| 🔟   | Save Checkpoints      | 2 min     | Save to Google Drive                |
| 1️⃣1️⃣ | Evaluate              | 2 min     | Test on legal questions             |
| 1️⃣2️⃣ | Export                | 2 min     | Save for deployment                 |

**Total Time: ~30-60 minutes** (depending on dataset size)

---

## 🎯 Expected Output

### Training Progress

```
Epoch 1/2
  Step 10/100: Loss 2.45, LR 0.0001, GPU 12GB/24GB
  Step 20/100: Loss 2.12, LR 0.0001, GPU 12GB/24GB
  ...
Epoch 1/2: Complete! Loss: 1.89
```

### Sample Inference

```
❓ Question: What is intellectual property?
✅ Answer: IP (Intellectual Property) includes patents, trademarks,
           copyrights, and trade secrets that protect creative works...
```

### Files Saved

```
💾 /content/drive/MyDrive/legal-faq-checkpoints/
   ├── legal-faq-training-20241225-120000/  (training checkpoints)
   ├── legal-faq-model-final/                (final model)
   └── legal-faq-export/                     (deployment-ready)
```

---

## 🔧 Customization

### Change Base Model

Edit cell 7️⃣:

```python
config.model_name = "meta-llama/Meta-Llama-3.1-8B-Instruct"  # or your model
```

Options:

- `mistralai/Mistral-7B-Instruct-v0.1` (default, 7B)
- `meta-llama/Meta-Llama-3.1-8B-Instruct` (8B, better quality)
- `meta-llama/Meta-Llama-3-70B-Instruct` (70B, needs A100)

### Adjust Training Parameters

Edit cell 7️⃣:

```python
config.num_train_epochs = 3        # More epochs = longer training
config.per_device_train_batch_size = 8  # Higher = more memory needed
config.learning_rate = 2e-4        # Lower = slower learning
```

### Use Custom Data Format

Edit cell 5️⃣ to handle your data structure:

```python
# If your data has different fields
prompt = PROMPT_TEMPLATE.format(
    instruction=item['question'],  # your field name
    input=item['context'],         # your field name
    output=item['answer']          # your field name
)
```

---

## ⚠️ Troubleshooting

### ❌ "Out of Memory" Error

**Solution**: Reduce batch size

```python
config.per_device_train_batch_size = 2  # Instead of 4
config.gradient_accumulation_steps = 4  # Instead of 2
```

### ❌ "HuggingFace Token Error"

**Solution**: Add token to Colab Secrets

```
Secrets (🔑) → Add new secret
Key: HF_TOKEN
Value: hf_xxxxxxxxxxxxxxxxx
```

### ❌ "GPU Not Available"

**Solution**: Change runtime type

```
Runtime → Change runtime type → Hardware accelerator: GPU (T4 or A100)
```

### ❌ Training Very Slow

**Solution**: Use A100 GPU (faster) or reduce dataset size

```python
train_dataset = train_dataset.select(range(100))  # Use 100 examples
```

---

## 📊 GPU Memory Usage

| Model      | Batch Size 4 | Batch Size 8 | Notes      |
| ---------- | ------------ | ------------ | ---------- |
| Mistral 7B | 12 GB        | 16 GB        | Fits T4    |
| Llama 8B   | 13 GB        | 18 GB        | Fits T4    |
| Llama 70B  | 24 GB        | 32 GB        | Needs A100 |

**Unsloth reduces memory by 75% vs standard training!**

---

## 🚀 Next Steps After Training

### 1. Download Model from Google Drive

```
legal-faq-export/ → Download to your machine
```

### 2. Use in Phase 3 Inference API

```bash
python src/inference/secure_inference.py \
  --checkpoint /path/to/legal-faq-export
```

### 3. Deploy FastAPI Server

```bash
python src/api/main.py --model-path /path/to/legal-faq-export
```

### 4. Scale with Kubernetes

```bash
kubectl apply -f kubernetes/inference-deployment.yml
```

---

## 💡 Tips & Best Practices

### ✅ Do:

- **Start small**: Use 100-500 examples to test, then scale up
- **Monitor GPU**: Check `nvidia-smi` output in cell outputs
- **Save checkpoints**: Training takes 30+ minutes, saves are important
- **Version control**: Keep metadata with each training run
- **Test inference**: Always evaluate on new questions

### ❌ Don't:

- Don't train on > 5000 examples without A100 GPU
- Don't use batch size > 8 on T4 GPU
- Don't forget to set HuggingFace token
- Don't close the browser during training (Colab will timeout)
- Don't exceed 12-hour runtime limit (restart for longer training)

---

## 📚 References

- **Unsloth Docs**: https://github.com/unslothai/unsloth
- **Google Colab Limits**: https://research.google.com/colaboratory/faq.html
- **LoRA Paper**: https://arxiv.org/abs/2106.09685
- **Legal FAQ Dataset**: Your own JSONL file

---

## 🤝 Support

Having issues?

1. **Check logs**: Scroll up to see error messages
2. **Check GPU**: Run `!nvidia-smi` to verify GPU availability
3. **Restart kernel**: Runtime → Restart → Rerun problematic cell
4. **Read docs/TRAINING_PIPELINE.md** for detailed API reference

---

## ✨ Key Benefits

✅ **Free GPU** - No hardware costs  
✅ **70% Faster** - With Unsloth optimization  
✅ **75% Less Memory** - 4-bit quantization  
✅ **Secure** - AES-256 encryption ready  
✅ **Production-Ready** - Export for deployment  
✅ **Full Integration** - Works with Phase 1 & 3

---

**Ready to train? Open the Colab notebook and run all cells! 🚀**
