# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm: `LoneLyGuy`
- Lớp: `L3B`
- Nơi nộp: [Repo bài nộp trên GitHub](https://github.com/Quoosc/K5-L3B-Track3-DAY19-LoneLyGuy-SyntheticDatasetLab) (mở [README.md](README.md)).
- Task nhóm chọn: Xếp lịch một phòng thực hành cho các nhóm học.

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Phạm Trấn Quốc | `2A202604113` | Environment, verifier, dataset và README |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## PhamTranQuoc-2A202604113

### Phần việc phụ trách

Là thành viên duy nhất của nhóm `LoneLyGuy`, tôi đảm nhận toàn bộ quy trình từ khâu định hình ý tưởng, thiết kế bài toán đến kiểm chứng kết quả cuối cùng:

- **Thiết kế Environment & Verifier ([lab19.py](lab19.py)):** Xây dựng bài toán xếp lịch một phòng thực hành cho các nhóm học, định nghĩa không gian trạng thái, quy cách đầu ra JSON và hệ thống ràng buộc kiểm tra tự động.
- **Pipeline Sinh, Chấm & Lọc Dataset ([lab19_runs.py](lab19_runs.py)):** Quản lý luồng gọi model local, ghi nhận log thô, chấm điểm, phát hiện trùng lặp và lọc tách dữ liệu đạt chuẩn (`kept`) cùng dữ liệu bị loại (`rejected`).
- **Tài liệu & Đối soát ([README.md](README.md), [TEAM.md](TEAM.md)):** Tổng hợp số liệu thực nghiệm trung thực, chỉ rõ giới hạn của hệ thống và chuẩn bị các lệnh kiểm chứng để người khác có thể tái lập hoàn toàn.

### Đóng góp cụ thể

#### 1. Định hướng bài toán và xây dựng bộ lọc Verifier

Trong bối cảnh của Lab 19, thay vì chọn một bài toán quá dễ khiến model luôn trả lời đúng hoặc quá khó khiến mọi lượt đều thất bại, tôi lựa chọn bài toán **xếp lịch một phòng thực hành cho các nhóm học**. Đây là bài toán có cấu trúc ràng buộc rõ ràng, gần gũi với thực tế nhưng vẫn đủ độ phức tạp để thử thách khả năng tuân thủ định dạng và suy luận ràng buộc của các mô hình ngôn ngữ nhỏ.

Tôi trực tiếp xác định năm lớp kiểm tra cốt lõi mà hàm `verify` phải thực thi nghiêm ngặt trên toàn bộ phản hồi của model:
1. Đảm bảo chuỗi đầu ra là JSON hợp lệ đúng quy cách, không bị bọc bởi văn bản thừa hay khối Markdown.
2. Kiểm tra từng mã buổi học phải xuất hiện đúng một lần, không bỏ sót và không lặp lại.
3. Xác minh giá trị ca học phải là số nguyên và nằm trong tập ca cho phép của từng nhóm.
4. Ràng buộc độc quyền tài nguyên phòng học: mỗi ca chỉ được phép chứa tối đa một buổi học.
5. Bảo toàn quan hệ thứ tự trước–sau giữa các buổi học có liên kết phụ thuộc với nhau.

#### 2. Tự thử lừa Verifier (Adversarial Sanity Check)

Để chắc chắn verifier không bị "qua mặt" bởi những câu trả lời có vẻ hợp lý về mặt hình thức nhưng sai về mặt logic, tôi thiết kế ca thử nghiệm đối kháng `[["A",1],["B",2],["C",2]]`. Điểm tinh tế của ca thử này nằm ở chỗ: tất cả mã buổi (`A`, `B`, `C`) đều đầy đủ và từng ca (`1`, `2`) đều hợp lệ nếu xét riêng lẻ từng nhóm. Tuy nhiên, về mặt tổng thể, hai buổi `B` và `C` lại cùng chiếm dụng phòng học ở ca `2`.

Kết quả quan sát ngay trong lần chạy đầu tiên đã chứng minh tính chặt chẽ của bộ chấm: verifier trả về **FAIL** đúng như kỳ vọng với thông báo lý do cụ thể *"Buổi B và C trùng phòng ở ca 2."* Song song đó, khi kiểm thử với hai phương án lịch hợp lệ khác nhau trên cùng đề bài, verifier đều ghi nhận **PASS**, khẳng định bộ chấm không bị quá khắt khe một cách máy móc.

#### 3. Phần trực tiếp kiểm tra và phần AI hỗ trợ

Trong suốt quá trình thực hiện, tôi đóng vai trò người định hướng, kiểm soát chất lượng và xác minh tính trung thực của toàn bộ sản phẩm:
- **Phần tôi trực tiếp thực hiện và kiểm tra:** Lên ý tưởng bài toán, chốt toàn bộ tiêu chí chấm của verifier và ca thử lừa; trực tiếp đọc soát logic sinh đề, chấm điểm và lọc trùng trong [lab19.py](lab19.py) cùng [lab19_runs.py](lab19_runs.py); tự tay chạy lại bộ kiểm thử, đối chiếu từng con số từ các tệp log gốc để bảo đảm không có sai lệch giữa code, dữ liệu và báo cáo trong [README.md](README.md).
- **Phần AI hỗ trợ:** Tôi sử dụng Codex như một trợ lý kỹ thuật để dựng nhanh khung mã nguồn, viết các ca kiểm thử đơn vị ban đầu, cấu hình luồng chạy model Qwen local thông qua `llama.cpp` b8500 và phác thảo cấu trúc tài liệu. Ở bước hoàn thiện cuối cùng, trợ lý AI trong phiên làm việc hiện tại tiếp tục hỗ trợ rà soát các yêu cầu nộp bài của lab, chạy kiểm chứng lại toàn bộ hệ thống test/audit và biên tập hoàn chỉnh phần tự thuật trong hồ sơ này.

#### 4. Phân tích kết quả thực nghiệm và giới hạn nhìn nhận được

Qua ba đợt chạy thử nghiệm trên CPU với định dạng GGUF `Q4_K_M`, bức tranh hiệu năng của model hiện lên rất rõ nét và hoàn toàn không có lỗi hạ tầng:
- **Đợt thử kết nối (`smoke`, 1 đề, 1 lượt):** Sử dụng `Qwen2.5-0.5B-Instruct`, ghi nhận 0 PASS, 1 FAIL, giúp xác nhận đường ống gọi model hoạt động ổn định.
- **Đợt `pilot` (3 đề seed 11–13, 6 lượt):** Vẫn dùng `Qwen2.5-0.5B-Instruct`, toàn bộ 6 lượt đều FAIL (pass rate 0%) do model có xu hướng bọc kết quả JSON trong khối Markdown, vi phạm quy tắc đầu ra thuần túy.
- **Đợt chính (`main`, 5 đề seed 21–25, 15 lượt):** Nâng cấp lên `Qwen2.5-1.5B-Instruct` kết hợp grammar giới hạn hình dạng JSON. Kết quả thu được **3 PASS** và **12 FAIL** (pass rate **20%**). Trong 3 lượt PASS (đều tập trung ở seed 24), hệ thống phát hiện **2 lượt trùng lặp** nên chỉ giữ lại **1 mẫu duy nhất** (`main-24-1-7d44c31f6586`) và loại **14 mẫu** (chẳng hạn `main-21-1-ab0bb171067a` bị lỗi lặp buổi A, `main-21-2-315c40b9e81f` chọn ca ngoài tập cho phép, hay `main-24-2-f0e39c4179d9` trùng lịch với mẫu giữ đầu tiên).

Tôi cũng thẳng thắn nhìn nhận những giới hạn còn tồn tại: verifier hiện mới giải quyết bài toán trên một phòng và mỗi buổi đúng một ca, chưa mở rộng sang nhiều phòng hay buổi học kéo dài; đồng thời quy mô đợt chính mới dừng ở 5 đề và chưa xuất hiện đề nào có cả PASS lẫn FAIL trong cùng các lượt thử, nên bộ dữ liệu hiện tại đóng vai trò minh họa rõ ràng cho quy trình sinh–chấm–lọc hơn là đánh giá độ tổng quát diện rộng.

#### 5. Bài học rút ra qua quá trình thực hiện

Trải nghiệm thực hành Lab 19 giúp tôi hiểu sâu sắc giá trị của một vòng lặp khép kín giữa **Environment – Verifier – Dataset**:
- **Định dạng đầu ra quyết định khả năng chấm tự động:** Qua đợt `pilot` với `Qwen2.5-0.5B-Instruct`, chỉ một thói quen bọc Markdown của model cũng đủ làm toàn bộ 6 lượt bị loại, cho thấy việc ép cấu trúc bằng grammar JSON ở đợt `main` là bước cải thiện thiết thực.
- **Số lượng sinh ra không đồng nghĩa với chất lượng dữ liệu:** Ở đợt `main`, trong 15 lượt sinh chỉ có 3 lượt vượt qua verifier và sau bước khử trùng lặp chỉ giữ lại được đúng 1 mẫu. Điều này minh chứng rõ ràng rằng bộ lọc tự động và cơ chế phát hiện trùng lặp đóng vai trò sống còn để giữ cho synthetic dataset thực sự sạch và có giá trị.
- **Tính minh bạch và khả năng tái lập là ưu tiên hàng đầu:** Việc lưu trữ đầy đủ log thô, tách rõ mẫu giữ/mẫu loại và cung cấp lệnh `audit` chạy lại được giúp mọi con số báo cáo đều đứng vững trước bất kỳ phép kiểm chứng nào.

### Bằng chứng

Mọi số liệu và kết quả nêu trên đều có thể được kiểm chứng độc lập, hoàn toàn offline bằng thư viện chuẩn của Python 3.11.9 ngay tại thư mục gốc của repository:

1. **Kiểm thử đơn vị ([tests/test_lab19.py](tests/test_lab19.py)):** Chạy `python -m unittest discover -s tests -p "test_*.py" -v` — bản ban đầu đạt **9/9** ca kiểm thử. Sau khi bổ sung kiểm tra 64 cách gán ca, lời nhắc tự kiểm và chỉ số JSON hợp lệ, bản nộp hiện tại đạt **12/12** (bao gồm kiểm tra JSON sai định dạng, thiếu/lặp mã buổi, ca ngoài tập cho phép, vi phạm thứ tự trước–sau, ca thử lừa trùng phòng, khả năng chấp nhận nhiều lịch hợp lệ và cơ chế đếm trùng lặp).
2. **Chấm điểm và đối soát tự động:** Chạy `python lab19.py score --run main` (trả về `SCORE OK main`) và `python lab19.py audit --run main` (trả về `AUDIT OK main`) để tính lại trực tiếp số lượt sinh, giữ và loại từ các tệp log gốc.
3. **Tệp dữ liệu và log đối chiếu:**
   - Log thô các đợt chạy: [runs/smoke](runs/smoke), [runs/pilot/raw.jsonl](runs/pilot/raw.jsonl), [runs/main/raw.jsonl](runs/main/raw.jsonl).
   - Kết quả tổng hợp và tập dữ liệu sau lọc: [data/summary.json](data/summary.json), [data/kept.jsonl](data/kept.jsonl), [data/rejected.jsonl](data/rejected.jsonl).

Tất cả các đợt chạy đều ghi nhận `infrastructure_errors: 0`, các con số giữa log thô, file tổng hợp và báo cáo khớp nhau tuyệt đối.

**Bằng chứng bổ sung.** Test kiểm đủ 64/64 cách gán của đề mẫu, với 5 PASS, 59 FAIL và 0 lệch nhãn. Thí nghiệm ghép trên 8 đề có 0/24 PASS với prompt gốc và 2/24 PASS với prompt tự kiểm. Xem [bảng và lệnh tái lập](README.md), [log đối chứng](runs/prompt_baseline/raw.jsonl) và [log tự kiểm](runs/prompt_selfcheck/raw.jsonl). Codex hỗ trợ bổ sung test, triển khai và chạy thí nghiệm, tính lại số liệu và cập nhật chứng cứ kỹ thuật.
