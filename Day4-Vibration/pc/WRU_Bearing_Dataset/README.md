## WRU_Bearing_Dataset

```
cd D:\github\mcu_ml\Day4-Vibration\pc
python make_vibration_dataset.py --source cwru_mat --mat_dir ".\archive" --out_dir . --window 256 --step 128 --max_per_file 300 --classes normal,inner,outer
python train_vibration_tflite.py --data_dir . --out_dir .
python make_validation_data.py --tflite vib_int8.tflite --test_npz vib_test.npz --out validation_vib_int8.npz
```




