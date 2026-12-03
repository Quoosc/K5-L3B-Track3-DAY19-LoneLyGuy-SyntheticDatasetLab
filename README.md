# Lab 19 · Xếp lịch phòng thực hành

**LoneLyGuy · L3B · Phạm Trấn Quốc · 2A202604113**

Nhiều nhóm học dùng chung một phòng. Mỗi buổi cần một ca được phép, các buổi dùng phòng ở các ca khác nhau và giữ đúng thứ tự. Environment sinh đề tiếng Việt theo seed, dựng trước một lịch khả thi và chỉ đưa ràng buộc cùng quy cách JSON vào prompt. Các đề và phản hồi dùng trong lab được tự sinh. [Code](lab19.py) · [Rubric](RUBRIC.md)

## Verifier và ca tự thử lừa

Đề mẫu có bốn ca, A ∈ {1, 3}, B ∈ {2, 4}, C ∈ {2, 3, 4}, A trước B. Đã duyệt **64/64** cách gán `(A,B,C)` và đối chiếu với 5 nghiệm liệt kê độc lập. Kết quả **5 PASS, 59 FAIL**, với **0 lịch sai được PASS** và **0 lịch đúng bị FAIL**. Phạm vi bao phủ 64 cách gán là đề mẫu này. Bộ test còn kiểm JSON, thiếu hoặc lặp mã, ca sai và quan hệ trước–sau. [Test](tests/test_lab19.py)

Ca thử lừa `[["A",1],["B",2],["C",2]]` có đủ mã và từng ca được phép. Kỳ vọng **FAIL**, thực tế **FAIL** với lý do “Buổi B và C trùng phòng ở ca 2.”

## Thí nghiệm đối chứng

Kết quả gốc ngày 03/12/2026 gồm smoke **0/1 PASS**, pilot **0/6 PASS** và main **3/15 PASS (20%)**, 12 FAIL, 2 PASS trùng, giữ 1, loại 14. Theo **lỗi đầu tiên** verifier trả về, 10/12 FAIL của main lặp mã A và 2/12 chọn ca 1 ngoài tập cho phép của A. Pilot và main khác cả model, grammar và seed, nên chênh lệch giữa hai đợt chưa xác định được tác động riêng của từng yếu tố. [Log smoke](runs/smoke/raw.jsonl) · [Log pilot](runs/pilot/raw.jsonl) · [Log main](runs/main/raw.jsonl) · [Số liệu gốc](data/summary.json)

Hai nhánh đối chứng được chốt trước khi chạy, mỗi nhánh **8 đề seed 31–38 × 3 lượt**. Cả hai dùng Qwen2.5-1.5B-Instruct GGUF Q4_K_M, llama.cpp b8500 CPU, cùng grammar, tham số lấy mẫu, seed lấy mẫu ghép từng lượt, quy cách JSON và verifier. Prompt cải tiến chỉ thêm một câu nhắc tự kiểm mã buổi, ca được phép, trùng ca và thứ tự. [Đối chứng: cấu hình, log, kết quả](runs/prompt_baseline) · [Tự kiểm: cấu hình, log, kết quả](runs/prompt_selfcheck)

| Chỉ số | Prompt gốc | Prompt tự kiểm |
| --- | ---: | ---: |
| Gọi | 24/24 (100%) | 24/24 (100%) |
| Phản hồi | 24/24 (100%) | 24/24 (100%) |
| JSON hợp lệ | 24/24 (100%) | 24/24 (100%) |
| PASS | 0/24 (0%) | 2/24 (8,3%) |
| FAIL | 24/24 (100%) | 22/24 (91,7%) |
| PASS trùng | 0/24 (0%) | 0/24 (0%) |
| Giữ | 0/24 (0%) | 2/24 (8,3%) |
| Loại | 24/24 (100%) | 22/24 (91,7%) |
| Lỗi hạ tầng | 0/24 (0%) | 0/24 (0%) |
| Đề có cả PASS và FAIL | 0/8 (0%) | 2/8 (25%) |

Ghép theo seed và lượt, 2 cặp chuyển từ FAIL sang PASS (seed 34 và 38), 22 cặp vẫn FAIL. Trong nhánh tự kiểm, lỗi đầu tiên của 22 lượt FAIL gồm lặp mã (10), trùng phòng (8), mã không hợp lệ (2) và sai thứ tự (2). [Mẫu giữ](runs/prompt_selfcheck/scored/kept.jsonl) · [Mẫu loại và lý do](runs/prompt_selfcheck/scored/rejected.jsonl)

## Tái lập offline

Chạy từ gốc repo với Python 3.11.9. `audit --run main` đối soát cả smoke, pilot và main. Hai nhánh mới xuất riêng dưới `runs/<tên đợt>/scored/`. `compare-prompts` tính lại phân bố lỗi và kết quả ghép cặp từ log gốc.

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python lab19.py audit --run main
python lab19.py audit --run prompt_baseline
python lab19.py audit --run prompt_selfcheck
python lab19.py compare-prompts
```

Để sinh lại, dùng bản sao riêng có cấu hình và chưa có log của đợt muốn chạy. Truyền `--run prompt_baseline` hoặc `--run prompt_selfcheck` cho `python lab19.py generate`, thêm `--server .lab19-local/llama-server.exe --weights .lab19-local/qwen2.5-1.5b-instruct-q4_k_m.gguf`. Dùng `score --run <tên đợt>` để xuất lại kết quả. [llama.cpp b8500](https://github.com/ggml-org/llama.cpp/releases/tag/b8500) · [Model Qwen](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)

## Giới hạn và khai báo AI

Verifier chấm tính khả thi cho một phòng, mỗi buổi dài một ca. Tính công bằng, lịch nhiều phòng và buổi kéo dài nằm ngoài phạm vi. Ở đợt chính, cả 3 lượt PASS đều cho cùng một lịch ở seed 24. Sau khi lọc, **4/5 đề không có lịch nào được giữ**. Dataset minh họa được cách chấm và lọc, nhưng một lịch giữ lại chưa đủ để đánh giá khả năng xếp lịch trên đề mới. Thí nghiệm đối chứng riêng chỉ bao phủ 8 đề ba buổi trên một model và một grammar. Codex hỗ trợ code, test, chạy model, đối soát và cập nhật báo cáo. [TEAM.md](TEAM.md)
