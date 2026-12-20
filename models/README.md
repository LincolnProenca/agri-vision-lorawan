# Model Weights

Trained model weights (`models/*.pt`, `.pth`, `.onnx`, `.tflite`, `.torchscript`, `.engine`) are tracked via **Git LFS** (see [`.gitattributes`](../.gitattributes)).

If you cloned this repository without LFS objects, fetch them with:

```bash
git lfs install
git lfs pull
```

## Local Checkpoint Inventory

| Filename | Task | Approx. Size | Source |
| --- | --- | ---: | --- |
| `yolov11s_bunch_best.pt` | Grape bunch detection — **best target mAP** (`mAP@50 = 0.742`, `mAP@50-95 = 0.498`) | 18.29 MB | `yolov11model/detect/train/weights/best.pt` |
| `yolov12s_bunch_best.pt` | Grape bunch detection & counting (YOLOv12s Turbo, Stage 4) | 17.77 MB | `yolov12modelTURBO (1)/detect/train4/weights/best.pt` |
| `yolov10_bunch_field.pt` | Field bunch detection (YOLOv10n) | 5.47 MB | `FazendaVisao/testecampo/cachos.pt` |
| `yolov10_bunch_alt.pt` | Alternate bunch checkpoint | 17.66 MB | `FazendaVisao/testes/cachos.pt` |
| `yolov10_fungal_best.pt` | `Folha` & `Fungo` detection (YOLOv10n, 101 epochs) | 5.45 MB | `ProjetoFazenda/train/weights/best.pt` |
| `yolov10_fungal_alt.pt` | Alternate fungal checkpoint | 5.49 MB | `FazendaVisao/testes/fungo.pt` |
| `field_best_33mb.pt` | Larger field-test checkpoint | 31.78 MB | `FazendaVisao/testecampo/best.pt` |