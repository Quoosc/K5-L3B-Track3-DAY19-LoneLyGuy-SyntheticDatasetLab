# Lab 19 · Xếp lịch phòng thực hành

**LoneLyGuy · L3B · Phạm Trấn Quốc · 2A202604113**

Một phòng dùng chung cho nhiều nhóm học. Model chọn một ca cho mỗi buổi trong các ca nhóm có thể học, theo đúng thứ tự giữa các buổi liên quan. Code sinh đề tiếng Việt từ seed bằng cách dựng lịch khả thi trước rồi tạo ràng buộc phù hợp. Prompt chỉ chứa đề và quy cách JSON. Các đề và phản hồi được sinh cho lab, không dùng dataset bên ngoài.

## Verifier và ca tự thử lừa

`verify` đọc toàn bộ phản hồi và kiểm JSON, từng mã buổi xuất hiện đúng một lần, ca nguyên thuộc tập cho phép, mỗi ca tối đa một buổi và quan hệ trước–sau. Ca `[["A",1],["B",2],["C",2]]` có đủ mã và từng ca đều được phép. Kỳ vọng **FAIL**, quan sát lần đầu **FAIL** với lý do “Buổi B và C trùng phòng ở ca 2.” Cùng đề đó có hai lịch hợp lệ đều **PASS**. [Code](lab19.py) · [Test](tests/test_lab19.py)

## Số liệu thực nghiệm ngày 03/12/2026

| Đợt | Đề | Gọi / sinh | PASS | FAIL | Trùng | Giữ | Loại | Pass rate | Đề có cả PASS và FAIL |
| --- | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| Thử kết nối | 1 | 1 / 1 | 0 | 1 | 0 | 0 | 1 | 0% | 0 |
| Pilot | 3 | 6 / 6 | 0 | 6 | 0 | 0 | 6 | 0% | 0 |
| Chính | 5 | 15 / 15 | 3 | 12 | 2 | 1 | 14 | 20% | 0 |

Không có lỗi hạ tầng. Pilot dùng Qwen2.5-0.5B-Instruct, seed 11–13 đều FAIL 2/2 vì phản hồi bọc Markdown. Đợt chính dùng Qwen2.5-1.5B-Instruct và grammar giới hạn hình dạng JSON. Seed 24 PASS 3/3, bốn seed còn lại FAIL 3/3. Hai model dùng GGUF Q4_K_M, chạy CPU qua llama.cpp b8500. [Cấu hình và log thử](runs/smoke) · [Pilot](runs/pilot) · [Đợt chính](runs/main) · [Summary](data/summary.json)

Mẫu loại `main-21-1-ab0bb171067a` lặp buổi A, `main-21-2-315c40b9e81f` chọn ca ngoài tập cho phép. `main-24-2-f0e39c4179d9` trùng lịch với lần giữ đầu tiên `main-24-1-7d44c31f6586`. [Mẫu giữ](data/kept.jsonl) · [Mẫu loại](data/rejected.jsonl)

## Kiểm lại và sinh dữ liệu

Từ gốc repo, dùng Python 3.11.9. Ba lệnh kiểm chạy offline bằng thư viện chuẩn.

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python lab19.py score --run main
python lab19.py audit --run main
```

Lệnh sinh đợt chính đã dùng bên dưới. Đổi `--run` thành `smoke` hoặc `pilot` và dùng file 0.5B cho hai đợt đầu. `generate` bỏ qua lượt đã có phản hồi. Để sinh lại toàn bộ, dùng bản sao riêng có cấu hình và chưa có `raw.jsonl`. [Phần sinh và audit](lab19_runs.py) · [llama.cpp b8500](https://github.com/ggml-org/llama.cpp/releases/tag/b8500) · [Qwen 0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) · [Qwen 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)

```powershell
python lab19.py generate --run main --server .lab19-local/llama-server.exe --weights .lab19-local/qwen2.5-1.5b-instruct-q4_k_m.gguf
```

## Giới hạn và khai báo AI

Verifier kiểm tính khả thi với một phòng, mỗi buổi đúng một ca. Lịch nhiều phòng, buổi kéo dài và chất lượng phân bổ ca nằm ngoài phạm vi. Đợt chính chỉ có 5 đề và 1 lịch giữ, chưa có đề chứa cả PASS và FAIL, nên dữ liệu hiện phù hợp để minh họa pipeline hơn là đánh giá độ tổng quát. Sáu checkpoint kỹ thuật đã chạy. Phần tự thuật cá nhân do Quốc hoàn tất. Codex hỗ trợ viết code, kiểm thử, chạy model, đối soát và soạn hồ sơ. [TEAM.md](TEAM.md) · [Rubric](RUBRIC.md)
