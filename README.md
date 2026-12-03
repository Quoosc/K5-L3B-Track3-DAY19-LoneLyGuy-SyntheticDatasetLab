# Lab 19 · Sinh dữ liệu xếp lịch phòng thực hành

**Phạm Trấn Quốc** · MSSV `2A202604113` · Lớp L3B · Nhóm LoneLyGuy

Nhiều nhóm học dùng chung một phòng thực hành. Model nhận đề bằng tiếng Việt và trả về một lịch dưới dạng JSON. Verifier kiểm từng ràng buộc của đề. Dataset giữ những lịch hợp lệ và chỉ giữ một bản khi cùng một đề có nhiều lượt trả về cùng một lịch. [Environment và verifier](lab19.py) · [Code sinh và lọc dữ liệu](lab19_runs.py) · [Rubric](RUBRIC.md)

## Verifier chấm một lịch như thế nào?

Mỗi mã buổi phải xuất hiện đúng một lần, ở một ca được phép. Hai buổi phải dùng hai ca khác nhau và mọi cặp có ràng buộc trước–sau phải đúng thứ tự. Khi sinh đề từ seed, chương trình dựng trước một lịch khả thi rồi tạo ràng buộc tương ứng. Model chỉ thấy đề và định dạng trả lời.

**Ca tự thử lừa.** Với A được chọn ca 1 hoặc 3, B chọn 2 hoặc 4, C chọn 2, 3 hoặc 4 và A phải trước B, lịch `[["A",1],["B",2],["C",2]]` có đủ ba buổi và từng buổi đều chọn ca được phép. Verifier trả **FAIL** đúng như kỳ vọng, với lý do “Buổi B và C trùng phòng ở ca 2.”

Trên riêng đề mẫu này, bộ test duyệt đủ **64 cách gán ca** và đối chiếu với 5 nghiệm liệt kê độc lập. Verifier chấp nhận đúng 5 lịch hợp lệ và loại đúng 59 lịch vi phạm. [Bộ kiểm thử](tests/test_lab19.py)

## Kết quả thực nghiệm · 03/12/2026

| Đợt | Số đề | Phản hồi | PASS | FAIL | Tỷ lệ PASS | Giữ | Loại |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Thử kết nối](runs/smoke/raw.jsonl) | 1 | 1 | 0 | 1 | 0% | 0 | 1 |
| [Pilot](runs/pilot/raw.jsonl) | 3 | 6 | 0 | 6 | 0% | 0 | 6 |
| [Đợt chính](runs/main/raw.jsonl) | 5 | 15 | 3 | 12 | 20% | 1 | 14 |
| [Đối chứng · prompt gốc](runs/prompt_baseline) | 8 | 24 | 0 | 24 | 0% | 0 | 24 |
| [Đối chứng · prompt tự kiểm](runs/prompt_selfcheck) | 8 | 24 | 2 | 22 | 8,3% | 2 | 22 |

**Đợt chính.** Có 3 phản hồi PASS, trong đó 2 lịch trùng với lịch đã giữ cho cùng đề. Trong 12 phản hồi FAIL, lỗi đầu tiên verifier ghi nhận là lặp mã A (10 lượt) hoặc chọn ca ngoài tập cho phép của A (2 lượt). Pilot và đợt chính dùng model, grammar và seed khác nhau, nên mức chênh lệch giữa hai đợt chưa xác định được tác động riêng của từng thay đổi. [Số liệu gốc](data/summary.json) · [Mẫu giữ](data/kept.jsonl) · [Mẫu loại và lý do](data/rejected.jsonl)

**Tác động của lời nhắc tự kiểm.** Hai nhánh dùng cùng 8 đề (seed 31–38), mỗi đề 3 lượt, cùng Qwen2.5-1.5B-Instruct Q4_K_M, llama.cpp b8500 trên CPU, grammar JSON, tham số và seed lấy mẫu. Thiết kế được chốt trước khi chạy. Thay đổi duy nhất là một câu nhắc model kiểm lại lịch. Cả 48 lần gọi đều nhận được JSON hợp lệ. Khi ghép từng lượt, **2 lượt chuyển từ FAIL sang PASS** (seed 34 và 38), 22 lượt vẫn FAIL. Hai seed này cũng là hai đề có cả PASS và FAIL ở nhánh tự kiểm, so với 0/8 đề ở nhánh gốc. Cả hai nhánh đều có 0 mẫu PASS trùng. [Hai lịch được giữ](runs/prompt_selfcheck/scored/kept.jsonl)

Trong 22 lượt tự kiểm còn FAIL, lỗi đầu tiên là lặp mã buổi (10), trùng phòng (8), mã buổi không hợp lệ (2) hoặc sai thứ tự (2). Kết quả đối chứng chỉ mô tả 8 đề có ba buổi trên một model và một grammar. Verifier hiện chấm tính khả thi cho một phòng, mỗi buổi dài một ca. Lịch nhiều phòng, buổi dài nhiều ca và tính công bằng khi phân bổ ca nằm ngoài phạm vi. [Các phản hồi bị loại](runs/prompt_selfcheck/scored/rejected.jsonl)

## Kiểm tra kết quả trên máy

Chạy từ thư mục gốc với Python 3.11.9. Các lệnh dùng thư viện chuẩn và log đã lưu, có thể chạy offline. Lệnh audit đầu tiên kiểm cả ba đợt ban đầu. Lệnh cuối ghép lại kết quả theo từng seed và lượt chạy.

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python lab19.py audit --run main
python lab19.py audit --run prompt_baseline
python lab19.py audit --run prompt_selfcheck
python lab19.py compare-prompts
```

<details>
<summary>Sinh lại dữ liệu đối chứng bằng model local</summary>

Dùng một bản sao repo có cấu hình của đợt muốn chạy và chưa có `raw.jsonl` của đợt đó. Ví dụ dưới đây giả định bộ chạy và trọng số model nằm trong `.lab19-local/`. [llama.cpp b8500](https://github.com/ggml-org/llama.cpp/releases/tag/b8500) · [Trọng số Qwen GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)

```powershell
python lab19.py generate --run prompt_selfcheck --server .lab19-local/llama-server.exe --weights .lab19-local/qwen2.5-1.5b-instruct-q4_k_m.gguf
python lab19.py score --run prompt_selfcheck
```

Đổi tên đợt thành `prompt_baseline` để chạy prompt gốc. Mỗi nhánh ghi kết quả vào `runs/<tên đợt>/scored/`.

</details>

**Khai báo AI.** Codex hỗ trợ viết code, kiểm thử, chạy model, đối soát số liệu và biên tập báo cáo. [Đóng góp cá nhân](TEAM.md)
