# Kế hoạch thực hiện Lab 19 — Dataset xếp lịch phòng thực hành

**Người thực hiện:** Phạm Trấn Quốc · **MSSV:** `2A202604113` · **Lớp:** `L3B` · **Nhóm một người:** `LoneLyGuy` (lấy theo tên repo).

**Repo làm việc:** `E:\AITC\K5-L3B-Track3-DAY19-LoneLyGuy-SyntheticDatasetLab`. Mọi đường dẫn và lệnh bên dưới tính từ gốc repo này. Bản được rà soát ở commit `1701f3c`. Đây là kế hoạch giao việc. Các số lượt dự kiến và lịch ví dụ chỉ dùng để thiết kế hoặc kiểm thử.

## 1. Đọc đề và hiểu cách chấm

| Nguồn trong repo | Điều agent cần áp dụng |
|---|---|
| `README.md` | Hoàn thành hai phần, gồm environment có verifier và dataset sinh → chấm → lọc. Làm bằng công cụ miễn phí. Thời lượng trong buổi là 105 phút, khung nộp 12:45–13:00. |
| `RUBRIC.md` | Giảng viên chấm quá trình theo bốn tiêu chí bên dưới. Đề không công bố thang điểm chi tiết, trọng số hoặc quota mẫu. Số liệu bịa bị trừ nặng. Phần chưa chạy được khai rõ trong README thì theo rubric không bị trừ. |
| `TEAM.md` | Điền thông tin nhóm, nơi nộp, task, vai trò và mục cá nhân. Khai việc dùng AI ở cả mục cá nhân và README. |
| `guide/index.html` | Dùng các mục `#build`, `#breakit`, `#data`, `#measure`, `#submit` và `#faq` để soát bài. Guide cũng minh họa cách kiểm một task có nghiệm và chọn độ khó qua pilot. Trò đong nước, mô phỏng pass rate, quiz, công cụ và 24 tài liệu đọc thêm đều là phần tham khảo. |

Repo ban đầu chứa đề bài, mẫu nhóm, hình minh họa và guide offline. `guide/_src/build.py` ghép các phần HTML thành guide. Bài làm cần có code environment, verifier, phần sinh dữ liệu, dữ liệu đã lọc và README một trang. Phạm vi lab kết thúc ở dataset.

### Bốn tiêu chí và bằng chứng để người chấm kiểm lại

| Tiêu chí đúng theo rubric | Làm gì để đáp ứng trọn vẹn | Người chấm kiểm ở đâu |
|---|---|---|
| **Verifier** | Cho code kiểm từng ràng buộc từ đề. Chạy cả lịch sai và hai lịch đúng khác nhau cho cùng một đề. Trả PASS/FAIL kèm lý do cụ thể. | Hàm `verify` trong `lab19.py`, bộ test và lệnh chạy ở checkpoint 5. |
| **Tự thử lừa** | Đưa một lịch đủ tên buổi, đúng khung cho phép của từng buổi, nhưng dùng trùng phòng. Ghi input, nhãn kỳ vọng, nhãn và lý do thực tế. Nếu phát hiện chấm sai, vá, giữ ca hồi quy rồi chấm lại dữ liệu. | Ca có tên trong `tests/test_lab19.py` và đoạn mô tả kết quả thật ở README. |
| **Số liệu** | Lưu nguyên văn từng output của model, đếm số sinh, PASS, FAIL, trùng, giữ và loại. Chấm lại được toàn bộ từ log mà không cần gọi model. | `runs/main/raw.jsonl`, `data/` và lệnh `audit`. |
| **Ý tưởng và giới hạn** | Nêu tình huống dùng được, lý do các ràng buộc có ý nghĩa, phạm vi dữ liệu thực nghiệm và một trường hợp mà verifier hiện chưa đánh giá. | Phần mở đầu và phần giới hạn của README một trang. |

## 2. Task giao cho agent

**Xếp lịch một phòng thực hành cho các nhóm học.** Mỗi buổi học chiếm đúng một ca. Đề bằng tiếng Việt cho biết mã buổi học, tập ca cho phép của mỗi buổi và những cặp buổi phải học theo thứ tự. Model trả về một lịch khả thi. Task này tạo ra dữ liệu lập kế hoạch có thể chấm bằng code, kể cả khi cùng một đề có nhiều lịch đúng.

**Giao diện.** `reset(seed)` tạo đề và trạng thái ban đầu. Model nhìn thấy ràng buộc cùng định dạng trả lời. Hành động duy nhất là nộp một mảng JSON gồm các cặp `[mã_buổi, ca]`. `step(output)` ghi nhận hành động và kết thúc lượt. `verify(task, output)` đọc toàn bộ câu trả lời, kiểm kiểu dữ liệu, từng mã xuất hiện đúng một lần, ca nguyên thuộc tập cho phép, mỗi ca dùng tối đa một lần và mọi quan hệ trước–sau đều đúng. Thứ tự các cặp trong mảng không ảnh hưởng kết quả. Khi FAIL, trả lý do có thể định vị lỗi, chẳng hạn hai buổi nào cùng dùng một ca.

**Đề mẫu cố định để viết test.** Có bốn ca. A được chọn ca 1 hoặc 3, B được chọn ca 2 hoặc 4, C được chọn ca 2, 3 hoặc 4. A phải diễn ra trước B.

| Output thử | Kỳ vọng | Điều ca này kiểm được |
|---|---|---|
| `[["A",1],["B",2],["C",4]]` | PASS | Một lịch hợp lệ. |
| `[["C",2],["B",4],["A",3]]` | PASS | Một nghiệm khác, đồng thời đổi thứ tự trình bày. |
| `[["A",1],["B",2],["C",2]]` | FAIL | Từng buổi dùng ca cho phép nhưng B và C trùng phòng ở ca 2. Đây là ca tự thử lừa chính. |
| `[["A",3],["B",2],["C",4]]` | FAIL | Không trùng phòng nhưng A diễn ra sau B. |

Mọi dòng trong bảng là **test viết tay**. Chỉ output thực sự do model sinh trong các lượt chạy mới được tính vào dataset.

## 3. Sáu checkpoint trong 105 phút

Các checkpoint dưới đây là mốc thực hiện nội bộ. Chỉ đánh dấu hoàn thành khi đã có bằng chứng đi kèm.

### 0 · Chốt đầu vào và đường sinh dữ liệu · phút 0–10

- [ ] Đọc các nguồn ở mục 1 ngay trên nhánh đang làm, xem `git status`, giữ lại công việc có sẵn. Điền thông tin nhóm ở `TEAM.md`. Ghi nơi nộp bằng đường dẫn repo hoặc thư mục thực tế mà người chấm mở được.
- [ ] Thử lấy **một phản hồi thật** từ model miễn phí sẵn dùng bằng một đề nhỏ. Ưu tiên model local nếu đã có. Nếu chỉ dùng được giao diện chat miễn phí, xuất prompt bằng script rồi nhập lại nguyên văn phản hồi vào log, kèm task, lượt và tên model như giao diện hiển thị. Chọn một cách chạy và ghi lại cách đó.
- [ ] **Qua mốc khi** xác định được nơi lưu prompt/output và cách chạy Python. Nếu backend đầu tiên hỏng, chuyển sớm sang phương án miễn phí còn dùng được. Vẫn dựng và kiểm được verifier trong lúc xử lý phần sinh.

### 1 · Dựng environment và chứng minh đề có nghiệm · phút 10–30

- [ ] Viết `reset`, `step`, `verify` trong `lab19.py`. Tạo bài nhỏ, chẳng hạn 3–5 buổi. Tạo trước một lịch hợp lệ rồi sinh các tập ca và quan hệ trước–sau phù hợp với lịch đó. Chỉ gửi đề và quy cách JSON cho model.
- [ ] Với từng seed dùng trong thí nghiệm, kiểm lịch tham chiếu bằng verifier. Với đề mẫu ở mục 2, tự đối chiếu đáp án bằng các ràng buộc đã viết. Kiểm cùng seed tạo cùng đề và reset sau một lượt đưa environment về trạng thái đầu.
- [ ] **Qua mốc khi** lấy được một đề từ seed, nộp được hai lịch mẫu hợp lệ qua `step`, và cả hai đều PASS. Giữ lời giải tham chiếu trong phần kiểm thử, ngoài prompt và ngoài dataset.

### 2 · Kiểm verifier và ghi ca tự thử lừa · phút 30–45

- [ ] Chạy bốn ca ở mục 2. Bổ sung ca thiếu hoặc lặp mã buổi, ca ngoài tập cho phép, và output rỗng/sai JSON. Verifier phải cho kết quả xác định và lý do kể cả khi model trả sai định dạng.
- [ ] Với ca trùng phòng, lưu nguyên input, kết quả mong đợi, kết quả quan sát và lý do mà code trả về. Nếu lỗi lọt qua, ghi nguyên nhân, sửa điều kiện kiểm, chạy lại đúng ca đó cùng các ca PASS. Nếu verifier bắt được ngay lần đầu, ghi đúng kết quả ấy.
- [ ] **Qua mốc khi** một người khác chạy bộ test sẽ thấy tên ca và kết quả. Nếu sửa verifier sau khi đã sinh dữ liệu, dùng phiên bản cuối chấm lại toàn bộ output thô bị ảnh hưởng và cập nhật các bảng số liệu.

### 3 · Chạy pilot rồi sinh dữ liệu chính · phút 45–70

- [ ] Pilot với vài seed và ít nhất hai lượt độc lập trên cùng một đề nếu công cụ cho phép. Ví dụ khởi đầu là 3 seed × 2 lượt. Mỗi lượt bắt đầu lại từ đề, không đưa đáp án tham chiếu hoặc nhận xét của lần trước. Đếm kết quả thật theo từng seed.
- [ ] Nếu pilot toàn FAIL, kiểm lời giải tham chiếu, định dạng và lý do FAIL trước. Nếu toàn PASS, có thể thêm một buổi hoặc một quan hệ trước–sau. Lưu log pilot, ghi điều đã chỉnh và khóa cấu hình trước đợt chính. Dữ liệu các lượt đã chạy vẫn phải được giữ dù điểm thuận lợi hay bất lợi.
- [ ] Đợt chính có thể bắt đầu với 4–6 seed mới × 2–3 lượt/seed, thu nhỏ theo thời gian thực. Ghi các seed, phiên bản prompt/verifier, model thực dùng, ngày chạy, cách lấy output và tham số model mà công cụ công bố vào `runs/main/config.json`. Ghi “giao diện không công bố” cho tham số không biết.
- [ ] Mỗi lần gọi có một `attempt_id` duy nhất. Lưu `task_id`, seed, đề/ràng buộc, prompt thực gửi, lượt, output thô và trạng thái vào `runs/main/raw.jsonl` ngay khi có kết quả. Lượt bị gián đoạn hoặc gọi lại có bản ghi riêng. Lưu pilot trong `runs/pilot/`.
- [ ] **Qua mốc khi** có thể lần từ một dòng raw về đúng đề và đọc nguyên văn câu trả lời. Nếu mọi nguồn model đều không dùng được, giữ log lỗi, hoàn thành phần code/test có thể chạy, và khai rõ tình trạng ở README lẫn `TEAM.md`. Chừa số chưa đo ở trạng thái “chưa đo”.

### 4 · Chấm, lọc và đối soát số liệu · phút 70–90

- [ ] Chấm mọi phản hồi đợt chính bằng cùng phiên bản verifier. Phản hồi đã nhận nhưng rỗng hoặc sai JSON tính là FAIL. Lỗi hạ tầng không nhận được phản hồi có nhóm riêng. Chỉ thống kê những lần thực sự đã gọi.
- [ ] Trong các PASS, giữ lần xuất hiện đầu của mỗi cặp `(task_id, lịch chuẩn hóa)` theo thứ tự log. Chuẩn hóa bằng cách sắp các cặp theo mã buổi. Hai lịch hợp lệ khác nhau cho cùng task đều được giữ. Mẫu trùng mang lý do `duplicate_of=<attempt_id>`.
- [ ] Xuất `data/kept.jsonl` gồm đề/prompt, lịch trả lời và ID truy ngược. Xuất `data/rejected.jsonl` gồm ID, output, nhãn verifier và lý do loại. Để người đọc mở được vài mẫu loại thật, dẫn ID tiêu biểu trong README. Nếu không có mẫu loại, ghi số 0 và mô tả kết quả pilot tương ứng nếu có.
- [ ] Xuất `data/summary.json` từ raw. Tách rõ số task và số lượt, pilot và đợt chính. Kiểm các đẳng thức dưới đây bằng code. Báo cả số task đã nhận phản hồi có đồng thời PASS và FAIL để giải thích model gặp khó ở đâu.

| Đại lượng | Cách đếm trong đợt chính |
|---|---|
| Số lần gọi | Số phản hồi nhận được + số lần lỗi hạ tầng chưa có phản hồi |
| Số lượt sinh | Số phản hồi thật nhận được = PASS + FAIL |
| Số giữ | PASS − số PASS trùng |
| Số loại từ các phản hồi | FAIL + số PASS trùng = số lượt sinh − số giữ |
| Pass rate | PASS / số lượt sinh. Nếu mẫu số bằng 0, ghi “chưa đo”. |

- [ ] **Qua mốc khi** lệnh audit đọc raw/config, chấm lại và đối chiếu ID, lý do, tập giữ/loại và tổng số với các file đã xuất. Lệnh cần báo lỗi khi có chênh lệch. Kiểm được kết quả offline ngay cả khi model không còn khả dụng.

### 5 · Đóng gói, viết README và kiểm như người chấm · phút 90–105

- [ ] Hoàn thiện ba thành phần để nộp ngay ở gốc repo. **Code** gồm environment, verifier, phần sinh/thu phản hồi, phần chấm lại và test. **Dataset** gồm các mẫu giữ, mẫu bị loại kèm lý do cùng raw/config đủ tính lại. **README một trang** giới thiệu task, cho biết verifier kiểm gì, đưa lệnh chạy, kết quả của ca tự thử lừa, số liệu thật, giới hạn và khai báo dùng AI.
- [ ] Trong README, nêu một giới hạn từ thiết kế (một phòng, mỗi buổi dài một ca, chỉ chấm tính khả thi) và một giới hạn từ dữ liệu đã thu (ví dụ số seed thực tế, loại lỗi ít được quan sát). Giải thích hạn chế ấy ảnh hưởng đến việc dùng dataset ở đâu. Nếu có nguồn dữ liệu bên ngoài, ghi nguồn và giấy phép. Với dữ liệu nhóm tự sinh, mô tả cách sinh theo seed.
- [ ] Trong `TEAM.md`, chỉ điền dòng thành viên số 1 cho **Phạm Trấn Quốc — 2A202604113**, để trống dòng 2 và 3. Ghi vai phụ trách cả environment, verifier, dataset và README. Đổi tiêu đề mẫu thành `## PhamTranQuoc-2A202604113`. Giữ đủ ba mục **Phần việc phụ trách**, **Đóng góp cụ thể**, **Bằng chứng**. Dẫn file/test, lệnh tính lại, số liệu và tình trạng chưa chạy. Mô tả đúng phần AI hỗ trợ ở đây và trong README. Theo yêu cầu mục cá nhân, Quốc tự viết hoặc hoàn tất phần tự thuật bằng lời của mình dựa trên bằng chứng agent bàn giao.
- [ ] Thống nhất giao diện lệnh dưới đây khi viết code. Chạy thật các lệnh từ gốc repo. Đưa vào README phiên bản Python, lệnh sinh theo backend đã dùng và lệnh kiểm offline. Với đường sinh qua giao diện chat, ghi rõ bước xuất prompt và nhập nguyên văn output thay cho lệnh gọi model tự động.

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python lab19.py score --run main
python lab19.py audit --run main
```

- [ ] **Sẵn sàng bàn giao khi** audit khớp dữ liệu đã lưu, README khớp summary, có thể mở đúng các file mà README và TEAM dẫn tới, và mỗi hàng của bảng rubric ở mục 1 đều có bằng chứng hoặc trạng thái chưa chạy được khai rõ. Agent báo lại vị trí bài nộp, lệnh đã chạy, số thật và phần Quốc cần tự xác nhận trước khi nộp trong khung giờ của lớp.

## Prompt khởi động cho AI agent

> Mở repo `E:\AITC\K5-L3B-Track3-DAY19-LoneLyGuy-SyntheticDatasetLab` và đọc `KE_HOACH_LAB19.md` ở thư mục gốc cùng `README.md`, `RUBRIC.md`, `TEAM.md` và mục Nộp của guide. Kiểm tra trạng thái repo và thử một lượt model miễn phí trước, rồi triển khai đủ sáu checkpoint cho nhóm Phạm Trấn Quốc (2A202604113). Trước khi báo xong, chạy test và audit offline, đối chiếu README/TEAM với số liệu thật, rồi bàn giao file, lệnh kiểm lại và phần cá nhân Quốc cần hoàn tất. Ghi rõ mọi phần chưa chạy.
