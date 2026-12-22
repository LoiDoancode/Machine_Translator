# AGENT.md — Quy tắc vận hành agent cho Machine_Translator (MT)

> **File này là gì:** quy tắc **vận hành** agent — ranh giới hành động, kỷ luật hạ tầng, nơi ghi issue,
> commit/push, và **cách tự-kiểm trước khi báo "xong"**. Chép nguyên file này sang repo mới cạnh
> `CLAUDE.md`, điền các chỗ `<...>`, xoá phần không áp dụng (đánh dấu `[OPT]`).
> **File này KHÔNG phải:** phương pháp luận viết tài liệu (Glossary/ADR/quy mô S-M-L) — thứ đó thuộc
> `CLAUDE.md` cạnh nó. Hai file, hai việc, đừng trộn. File này chỉ tự có hiệu lực mỗi phiên nhờ dòng
> bootstrap ở `CLAUDE.md` §0.5.

**Mục lục:** **§0 giao tiếp theo Pyramid Principle [BẮT BUỘC]** · §1 ranh giới hành động · §2 trước khi đổi hạ tầng/bảo mật · §3 ghi issue — một nguồn sự
thật · **§4 test & NGHIỆM THU TẤT ĐỊNH (N0/N1/N2 · UI qua Playwright)** · §5 commit/push · **§6 bằng chứng trước khi tuyên
bố (tự-review bắt buộc)** · §7 vòng lặp Issue→PR (chi tiết ở `GIT-FLOW.md`, chỉ đọc khi đã chọn O7-A) ·
**§8 research web (học thuật + industry) — TỰ ĐỘNG trước khi chốt phương án/root-cause khó** · **§9 đặt
tên trong code/file LUÔN tiếng Anh** · **§10 việc chạy nền: không vòng chờ, dọn tác vụ nền trước khi báo xong** · **§11 điều phối nhiều agent: token,
chất lượng, tốc độ**.

---

## 0. [BẮT BUỘC] Giao tiếp và viết theo Nguyên tắc Kim tự tháp (Pyramid Principle)

Mọi thứ bạn viết cho người khác đọc — trả lời chủ dự án, Issue, comment, PR, báo cáo thí nghiệm, HANDOFF — theo
**đỉnh → thân → đáy** (`CLAUDE.md` L8, nguồn duy nhất của định nghĩa):

1. **Đỉnh:** câu đầu là kết luận/điều quan trọng nhất; cần người quyết thì nêu **câu hỏi + khuyến nghị** ngay đầu.
2. **Thân:** 3–4 ý cùng loại trả lời "Vì sao?" / "Làm thế nào?", mỗi ý mở bằng một câu tiêu đề.
3. **Đáy:** số liệu (có mẫu số), lệnh, liên kết nằm dưới ý nó chứng minh.
4. **Thuật ngữ, tên kho, viết tắt lần đầu: giải thích một cụm ngắn.** Không kể theo dòng thời gian, không để kết luận ở cuối.
5. Trước khi gửi tự hỏi: câu đầu đứng một mình có đủ hiểu không? có khuyến nghị + việc cần quyết không? ý thân ≤ 4 và cùng loại không? số nào thiếu mẫu số/nguồn không? thuật ngữ lần đầu đã giải thích chưa?

Issue/PR/comment mở đầu bằng `**Kết luận:** …` (+ `**Cần quyết:** …`).

---

## 1. Ranh giới KHÔNG được tự ý vượt qua

Điền cụ thể cho project của bạn — đây là khuôn, không phải luật chung chung:

- ★**KHÔNG tự ý sửa cấu hình huấn luyện/hạ tầng lõi** (`configs/transformer_base.yaml`, siêu tham số đang train, hoặc ghi đè checkpoint/dữ liệu đã xử lý trong `data/processed/`) trừ khi chủ tường minh yêu cầu. Nghi hiệu năng/hành vi KHÔNG phải giấy phép tự sửa — báo cáo phát hiện + đề xuất, chờ quyết định, KHÔNG tự thi hành.
- **KHÔNG kết luận "hỏng/treo/lỗi" từ một mẫu đơn hoặc thiếu kiên nhẫn.** Đo lại đúng kịch bản gốc, đủ
  lâu, trước khi báo cáo là sự cố. Đừng bắn thử-nghiệm phụ chạm hạ tầng dùng-chung để "cô lập nghi vấn"
  khi một phép đo kiên nhẫn hơn là đủ.
- **KHÔNG lưu secret ra ngoài phạm vi project** mà không xin phép rõ ràng (vd `~/.git-credentials` toàn
  hệ, ngoài thư mục repo). Sandbox chặn ghi-ngoài-project là tín hiệu ĐÚNG — không tìm cách lách, dừng
  lại và giải thích, để chủ tự làm hoặc tự quyết cho phép.
- **KHÔNG push khi chưa được yêu cầu/ngữ cảnh chưa rõ** — commit local trước; hỏi hoặc chờ xác nhận
  trước khi đẩy lên remote dùng chung. Token do user đưa trong chat → dùng **one-off qua URL**
  (`git push https://oauth2:<token>@host/...`), không tự ý ghi vào credential store toàn hệ.

## 2. Trước khi đổi bất kỳ cấu hình hạ tầng/bảo mật nào

1. **So sánh code đang chạy với repo HEAD trước khi bật/tắt bất kỳ cổng bảo mật nào:**
   ```
   git -C <repo> log -1 --format='%h %cI %s'
   docker inspect <image>:latest --format '{{.Created}}'   # ⚠ image, KHÔNG phải container (.Created của
                                                             #   container chỉ là lúc restart, có thể tái dùng
                                                             #   image cũ — bẫy thật đã gặp ở project nguồn)
   ```
   Lệch → **rebuild trước**, đừng suy luận "chắc là được".
2. Rebuild → restart → **verify từng bước bằng lệnh thật** (curl matrix, preflight, smoke).
3. Sau khi đổi xong: chạy lại preflight/smoke **mọi phía chạm nhau**. Coi preflight FAIL sau thay đổi là
   nghiêm trọng dù chức năng chính vẫn chạy được — preflight tự nó có thể có bug sót.

## 3. Ghi Issue / Feature / Task — MỘT nguồn sự thật, không phân mảnh

Chọn MỘT trong hai theo O7 — điều kiện chọn (số AGENT chạy đồng thời, không phải số người) ở `CLAUDE.md`
§11, ngay dưới bảng O. Ghi rõ trong `docs/README.md` đã chọn cái nào.

- **Dự án này đã chọn O7-B** (ghi tại [`docs/README.md`](docs/README.md)): mọi vòng "raise issue → fix → verify" ghi vào [`docs/roadmap.md`](docs/roadmap.md) `§TODO` (khuôn `CLAUDE.md` §5.4, trạng thái ⬜/🔨/✅ theo L5). Không tạo file log rời (`ISSUES.md`/`CHANGELOG.md`).
- **O7-A (chưa kích hoạt):** chỉ chuyển sang GitHub Issue khi có ≥2 agent chạy song song trên cùng repo.

Đổi TODO/Issue **CÙNG COMMIT** với code fix — doc lệch code = nợ kỹ thuật, coi như việc chưa xong.

## 4. Test & NGHIỆM THU TẤT ĐỊNH — chạy ở MÁY (local-first) · tầng A vs cần GPU/hạ tầng sống

### 4.1 Nguyên tắc gốc: tất định nằm ở BỘ CHẤM + DỮ LIỆU ĐÓNG BĂNG, không nằm ở thứ được chấm

**Đơn vị nghiệm thu** = một lệnh chạy được, trả **phán quyết ĐẠT/KHÔNG ĐẠT**, sao cho **cùng commit + cùng
dữ liệu đã đóng băng ⇒ cùng phán quyết**, ai chạy, chạy lúc nào cũng vậy. Mỗi việc (Issue/§TODO) có ≥1
đơn vị nghiệm thu, **khai TRƯỚC khi code** (kể cả ngưỡng), và **đã từng ĐỎ** trên nhánh nền trước khi fix
(negative control, `CLAUDE.md` §6.4) — đơn vị chưa từng đỏ chưa chứng minh nó đo được thay đổi.

Thứ KHÔNG BAO GIỜ được làm phán quyết nghiệm thu, vì chạy lại có thể ra kết luận khác:
- output sống của LLM/model (không tất định dù `temperature=0` — đổi phiên bản phía nhà cung cấp, đổi
  batching, đổi phần cứng đều làm lệch);
- LLM-as-judge chạy sống (mẫu số do chính judge quyết — `CLAUDE.md` §6.3);
- reviewer bằng LLM (skill `/code-review`) — nó **sinh finding**, không **ra phán quyết** (xem `GIT-FLOW.md`
  § "Năm cổng", G4);
- agent tự lái trình duyệt qua **Playwright MCP** để "check giao diện" — cũng là LLM điều khiển, cũng chỉ
  **sinh finding** (§4.4);
- "nhìn output thấy ổn" của người — đó là review, không phải nghiệm thu.

**Ba cấp nghiệm thu** — phân theo vị trí của thứ không tất định, không theo độ quan trọng:

| Cấp | Nghiệm thu cái gì | Cách làm cho tất định | Chạy ở đâu |
|---|---|---|---|
| **N0 — Core/platform** | Logic, bất biến, hợp đồng của lõi | Thành phần không tất định (LLM, mạng, đồng hồ, random) thay bằng **fake/stub** do core định nghĩa; assert chính xác (giá trị, schema, property-based với seed cố định) | Tầng A — CI chặn |
| **N1 — Phần mở rộng/domain** (adapter model mới, plugin domain, nhánh nghiệp vụ) | Phần mở rộng cắm **đúng hợp đồng** của core | **Bộ contract test do CORE cung cấp** — mọi adapter chạy CÙNG một bộ, adapter không tự viết tiêu chí cho chính nó. Lời gọi model thật được **ghi lại một lần (record) thành cassette**, CI chỉ **replay** | Tầng A — CI chặn (replay không cần hạ tầng sống) |
| **N2 — Chất lượng output không tất định** (model/prompt/domain có ĐỦ TỐT không) | Hành vi thật của thứ không tất định | (1) **Golden set đóng băng**, có version · (2) pin model + version + prompt-version + tham số · (3) chạy sống MỘT lần ⇒ **snapshot output có hash** · (4) **bộ chấm tất định** (exact/schema/regex/sai số số học) trên snapshot so với **ngưỡng đã khai trong Issue trước khi chạy** · (5) báo cáo theo `CLAUDE.md` §6 (mẫu số, `None`, `n`) | Sinh snapshot: tầng B. **Chấm lại snapshot: tầng A — CI chặn** |

Luật riêng của N2 (thiếu một cái là phán quyết hết tất định):
- **Sinh lại snapshot = một LẦN NGHIỆM THU MỚI**, không phải "chạy lại cho xanh". Mọi lần sinh cho cùng
  một Issue đều ghi vào PR (hash + phán quyết) — chọn lần đẹp nhất trong N lần chạy là gian lận mẫu số.
- Cần LLM-as-judge thì **output của judge cũng là một phần snapshot** (đóng băng, pin version, kèm
  coverage `CLAUDE.md` §6.3); phán quyết tính tất định từ đó. Ưu tiên bộ chấm không-LLM khi làm được.
- Ngưỡng khai trước, không chỉnh sau khi thấy số. Đổi ngưỡng = sửa SPEC của Issue, ghi lý do.
- Snapshot nhỏ → commit vào repo (`acceptance/snapshots/`); lớn → kho artifact, repo giữ hash + đường dẫn.

**Core vs phần mở rộng — ví dụ chuẩn:** thêm một model LLM để xử lý kết quả agent. KHÔNG nghiệm thu bằng
"chạy thử thấy model trả lời ổn". Làm đúng thứ tự: (1) core định nghĩa interface + fake + bộ contract
test + bộ chấm → nghiệm thu **N0**; (2) model mới là một adapter → qua bộ contract của core bằng replay
(**N1**); (3) chất lượng của nó → golden set + snapshot + ngưỡng khai trước (**N2**). Output model dao động
giữa các lần chạy KHÔNG làm phán quyết dao động theo — phán quyết chỉ đọc snapshot đã đóng băng.

**Flaky = loại khỏi cổng ngay.** Một đơn vị cho kết quả khác nhau trên CÙNG commit không phải đơn vị
nghiệm thu: cách ly (quarantine) + mở Issue sửa, KHÔNG retry-cho-tới-khi-xanh. `check.sh --acceptance`
chạy mỗi đơn vị 2 lần và đỏ nếu PHÁN QUYẾT lệch (§4.2) — chỉ bắt được lệch thô, KHÔNG chứng minh tất
định. Tất định phải đến từ thiết kế (fake, replay, snapshot, seed cố định), không từ việc chạy lại.

### 4.2 Hiện thực bằng máy

Mỗi đơn vị nghiệm thu là một file chạy được `acceptance/<issue-id>-<slug>.sh` (exit 0 = ĐẠT; exit 77 =
không chạy được, **tính là ĐỎ**; khác = KHÔNG ĐẠT). `./scripts/check.sh --acceptance` chạy tất cả, mỗi cái
2 lần. Thư mục chưa có đơn vị nào = SKIP (cảnh báo, chưa đỏ — repo mới chưa nghiệm thu gì là hợp lệ).
**Ép bằng máy:** `check.sh` lấy số Issue từ `Closes/Fixes/Resolves[:] #N` trong mô tả PR (`PR_BODY` —
`post-merge.sh` tự truyền khi chạy lại trên commit merge) hoặc, khi không có `PR_BODY`, từ tên nhánh
`agent/<N>-*` → thiếu `acceptance/<N>-*.sh` = ĐỎ. **Local-first:** GitHub giới hạn Actions nên phán quyết
KHÔNG dựa vào CI — chạy ở máy (trước PR · hook `pre-push` · `post-merge.sh` trên commit merge); CI là [OPT]. **Không** bắt được: đóng
qua URL đầy đủ, qua sidebar "Development", qua từ khoá trong commit message — dùng `Closes #N` trong mô tả
PR. Ở O7-B (không PR, không nhánh `agent/*`), luật này chỉ là kỷ luật — tự kiểm ở §6.

### 4.3 Tầng chạy: A (máy trống) vs B (hạ tầng sống)

Bất kỳ project nào có ≥1 test đụng model/DB-sống/GPU sẽ cần ranh giới này sớm hay muộn — đặt tên tường
minh ngay từ Sprint 0 rẻ hơn nhiều so với để hook/CI tự khám phá qua timeout.

| Tầng | Gồm gì | Chạy ở đâu | Cơ chế phân biệt (MÁY, không phải quy ước bằng lời) |
|---|---|---|---|
| **A — chạy được trên máy trống** | static (cú pháp/boundary/lint nhóm bắt lỗi thật) · smoke THUẦN · test plumbing/logic thuần · **N0 · N1 (replay) · chấm lại snapshot N2** | `./scripts/check.sh --all` + `--acceptance` ở máy agent/dev, hook `pre-push`, `post-merge.sh` (worktree tạm), và CI [OPT] — không GPU, không service sống | Marker/naming quy ước rõ ràng — vd docstring `PURE smoke`, `test_*`, `acceptance/*.sh` |
| **B — cần GPU/hạ tầng sống** | **sinh** snapshot N2 · **record** cassette N1 · e2e với DB/service thật | **CHỈ** máy dev/máy hạ tầng thật, chạy CÓ CHỦ ĐÍCH — **KHÔNG BAO GIỜ** trong `--acceptance`/hook/CI. Sản phẩm của tầng B (snapshot/cassette) được commit/lưu để tầng A chấm lại | KHÔNG mang marker tầng A; đặt tên khác hẳn (`eval_*`, `record_*`, `*_e2e`) |

Liệt kê CỤ THỂ tầng B theo module ngay khi phát hiện (đừng để "ngầm hiểu") — bảng trống dưới đây điền
dần:

| Module tầng B | Cần gì mới chạy được |
|---|---|
| `train.py` (`src/training/trainer.py`) | Dữ liệu IWSLT'15 đã xử lý (`data/processed/`) + GPU (hoặc thời gian chạy dài) |
| `evaluate.py` | Checkpoint đã huấn luyện + tập test `tst2013` |
| `benchmark_models.py` | Checkpoint / mô hình tiền huấn luyện (`EnViT5`, `VinAI-v2`, `TranslateGemma`) + GPU / `COMET/xCOMET` |
| `app/demo.py` | Checkpoint đã huấn luyện + giao diện Gradio sống |

★ **Tầng A của dự án này (chạy được ngay trên CPU/máy trống):** `pytest tests/` (kiểm tra shape, attention, masks, encoder, decoder, causal leak, Noam LR).

★ Hook, `post-merge.sh` và workflow CI [OPT] **CHỈ được phép** gọi `./scripts/check.sh` (`--all` và
`--acceptance` = tầng A nguyên vẹn). Không nơi nào gọi trực tiếp file tầng B. Thêm module tầng A mới thì tự động được gom vào (marker/naming, không sửa
workflow); thêm module tầng B thì **đừng gắn marker tầng A** — gắn nhầm là cách nhanh nhất khiến cổng đỏ
oan vì thiếu hạ tầng, tưởng nhầm là lỗi code.

★ **Bài học đáng nhớ (nguồn: dự án quan sát được):** test không ai chạy tự động sẽ **thối lặng lẽ** —
code đổi có chủ đích, test không cập nhật theo, rồi im lặng đỏ hàng tháng không ai biết vì không ai
chạy nó. Không phải "test tệ", mà là "test không nằm trong vòng lặp nào cả". Gắn vào `check.sh` (và hook `pre-push`) ngay
khi viết test đầu tiên, đừng để dồn.

### 4.4 Giao diện — Playwright MCP để NHÌN, Playwright test để PHÁN QUYẾT

Project có giao diện thì dựng Playwright MCP **ghim phiên bản** (cách dựng + vì sao ghim: GIT-FLOW.md §
"Bộ công cụ agent khi dựng O7-A" — đọc riêng mục đó, kể cả khi dùng O7-B). Agent dùng nó để **xem** UI và **sinh finding**, như `/code-review`. Mỗi finding
về giao diện → một test Playwright dạng script (cùng `playwright-core` đã khoá, viewport cố định, tắt
animation, dữ liệu/đồng hồ cố định, backend fake/replay) đặt trong đơn vị nghiệm thu — **đó** mới là phán
quyết. So ảnh chụp: ảnh baseline là snapshot đóng băng (luật N2: chụp lại baseline = lần nghiệm thu mới,
ngưỡng sai khác khai trước).

## 5. Commit / Push

- Message: dòng đầu `type(scope): tóm tắt` (đọc `git log -5` để khớp giọng/quy ước đã dùng trong repo
  trước khi viết commit đầu tiên của session) + thân giải thích gốc-rễ/fix/verify.
- Set `git config user.name/user.email` khớp tác giả đã dùng trong repo (`git log -1 --format='%an <%ae>'`)
  nếu identity local chưa cấu hình — đừng bịa danh tính khác.
- **Push khi:** user yêu cầu rõ, hoặc đang nối tiếp trực tiếp một chu trình mà user vừa tự chuẩn bị
  credential cho việc đó — vẫn nói rõ mình sắp/đã push, không âm thầm.

## 6. Bằng chứng trước khi tuyên bố — tự-review BẮT BUỘC trước khi báo "xong"

> **Nguồn:** rút từ va chạm thật trong một phiên làm việc — agent viết một bảng markdown có `|` trần
> trong ô (vỡ table khi render) và viết "xem §TODO" trỏ tới một mục **chưa hề tồn tại** — cả hai đều là
> tuyên bố sai mà chính agent không phát hiện ra cho tới khi được hỏi thẳng "có vấn đề gì không?". Đây
> là dạng cụ thể của L5 (`CLAUDE.md`) mà đáng được tách ra như một BƯỚC, không chỉ một nguyên tắc.

Trước khi nói một việc **đã xong** (đóng TODO, đóng Issue, báo cáo kết quả), tự chạy checklist này —
đừng tin trí nhớ trong hội thoại, **grep/chạy lại thật**:

- [ ] Mọi `§TODO`/ID (`GLOSS-*`, `ADR-*`, số Issue) vừa trích dẫn — **grep để xác nhận nó thật sự tồn
      tại** ở đúng chỗ đã trỏ tới, không phải "chắc là có ghi ở đâu đó".
- [ ] Mọi bảng markdown vừa viết — quét `|` trần bên trong code-span/nội dung ô (vỡ table khi render);
      không tự tin "chắc markdown parser hiểu được".
- [ ] Mọi lệnh **Verify** ghi trong doc — **đã thực sự chạy trong phiên này**, không phải nhớ lại/suy ra
      từ một lần chạy trước đó có thể đã cũ.
- [ ] Mọi con số/tỉ lệ — có mẫu số đi kèm (`CLAUDE.md` §6.1); chưa đo được ghi `None`, không phải `0`.
- [ ] Việc vừa xong có **đơn vị nghiệm thu tất định** (§4.1): đã khai trước khi code, đã thấy ĐỎ trên
      nhánh nền, giờ XANH qua `./scripts/check.sh --acceptance`. "Chạy thử thấy output ổn" không đạt.
- [ ] Nếu vừa sửa code dựa trên "hợp đồng cũ lệch hợp đồng mới" — đã **đọc source thật** của hàm/field
      đó để xác nhận hợp đồng mới, không đoán từ tên biến hay từ thông báo lỗi một mình.

Việc này **không thay thế** review của người — nó là NGƯỠNG TỐI THIỂU trước khi đưa việc gì đó cho người
đọc coi là đáng tin. Bỏ bước này không tiết kiệm được thời gian thật, vì người đọc sẽ phải tự phát hiện
lại đúng những lỗi bước này bắt được.

## 7. Vòng lặp làm việc: Issue → worktree → implement → cổng → PR → review → merge [OPT — chỉ khi chọn O7-A]

Chi tiết (lý do từng bước, cổng G1–G5, SPEC/PLAN, run record) ở **`GIT-FLOW.md`**; nhiều repo phụ thuộc
nhau ở **`MULTI-REPO.md`** — đây chỉ là checklist thao tác:

1. `git worktree add .worktrees/<slug> -b agent/<issue-id>-<slug> origin/<nhánh-nền>` + overlap scan.
2. **Viết đơn vị nghiệm thu TRƯỚC** (`acceptance/<issue-id>-<slug>.sh`, cấp N0/N1/N2 theo SPEC, §4.1) →
   chạy trên nhánh nền → phải ĐỎ.
3. Implement trong ranh giới SPEC. **Gặp chỗ MƠ HỒ → DỪNG, hỏi ở Issue, KHÔNG tự suy diễn.**
4. `./scripts/check.sh --all && ./scripts/check.sh --acceptance` — ĐỎ thì tự sửa, đừng mở PR. (Hook
   `pre-push` chạy lại tĩnh + nghiệm thu; cài bằng `scripts/install-hooks.sh`.)
5. Chạy §6 → mở PR (`Closes #NN`) → chạy lại theo đúng mô tả PR:
   `PR_BODY="$(gh pr view <PR> --json body -q .body)" ./scripts/check.sh --acceptance` → dán vào "Phán quyết
   nghiệm thu". Không cần CI (GitHub giới hạn Actions — local-first, §4.2).
6. `/code-review` trên diff — BẮT BUỘC trước MỌI merge, ai bấm cũng vậy (chốt 2026-09-13). Mỗi finding
   → **sửa/thành test tất định** (quay lại bước 4) hoặc **bác bỏ kèm lý do** trong PR. Không finding nào
   để trống. **Điểm dừng:** lần review sau chỉ chạy trên **phần diff thêm vào kể từ lần trước** (các commit
   sửa finding), không chạy lại toàn diff — review không tất định, chạy lại toàn bộ thì finding mới sinh
   mãi. Lượt delta sạch hoặc mọi finding của nó đã xử lý ⇒ xong.
7. Merge — người bấm, hoặc agent **CHỈ khi** được trao quyền (`constitution.md`).
8. **Đóng vòng — BẮT BUỘC ngay sau merge:** `./scripts/post-merge.sh <PR> --dry-run` → đọc → chạy thật
   `./scripts/post-merge.sh <PR>`. Script chỉ làm khi PR **MERGED** và **nghiệm thu chạy LẠI trên chính
   commit merge XANH** (worktree tạm; CI [OPT] nếu có thì cũng phải SUCCESS), rồi theo thứ tự: đóng Issue
   mà PR đóng (nếu GitHub chưa tự đóng) → đóng **epic** khi mọi Issue con đã đóng và nghiệm thu riêng của
   epic XANH → raise epic/story cho plan mà PR thêm/sửa → `git worktree remove` (không `--force`) → `git branch -D` →
   xoá nhánh remote → `fetch --prune`. Chi tiết: `GIT-FLOW.md` § "Sau merge — đóng vòng". Cuối cùng
   cập nhật `HANDOFF.md`. Không đóng vòng ⇒ `git branch --list 'agent/*'` thôi còn đúng là "đang làm".

Nếu chưa chọn O7-A (đang dùng O7-B — sửa thẳng, ADR khi đảo quyết định): bỏ qua §7, dùng §3 (roadmap
§TODO) làm nguồn việc-đang-mở.

## 8. Research web (học thuật + industry) — TỰ ĐỘNG, không đợi được nhắc

> **Nguồn:** phát hiện thật trong một phiên làm việc — agent root-cause một bug (confirm-pass gộp-nhầm
> tài liệu, đo được `P=1.000 R=0.786`) bằng dữ liệu thật, mở Issue `decision-needed` liệt kê 4 phương án
> THUẦN suy luận nội bộ. Owner phải tự nhắc "research web đi" agent mới tra cứu — và khi tra, 3 nguồn
> độc lập (một benchmark ngành có SỐ ĐO, một sản phẩm production mã nguồn mở, một đề xuất OSS đang mở)
> **đều** xác nhận đúng hình dạng lỗi đã đo (precision cao/recall thấp là lỗi hệ thống của cả ngành, không
> phải hiện tượng riêng), ủng hộ trực tiếp 1 trong 4 phương án, và lộ ra thêm 1 phương án MỚI chưa từng
> nghĩ tới (confidence-gated, đối xứng với cơ chế HITL-gộp đã có). Việc này lẽ ra phải là bước MẶC ĐỊNH,
> không phải việc cần nhắc riêng mỗi lần.

**Khi nào TỰ ĐỘNG research (không đợi owner nói "research đi"):**
- Đang viết một Issue `decision-needed` (`GIT-FLOW.md` § "Hai mẫu Issue") — nghĩa là đang liệt kê phương
  án chỉ từ suy luận nội bộ, chưa đối chiếu xem ai khác đã gặp/giải bài toán này chưa.
- Root-cause một bug đã xác định THẬT (không suy đoán) nhưng cách sửa có ≥2 hướng hợp lý, không hướng
  nào rõ ràng vượt trội chỉ từ logic nội bộ.
- Sắp viết một ADR nền tảng (`CLAUDE.md` L1) cho một quyết định kiến trúc nhiều khả năng đã có tiền lệ
  ngành (giao thức, thuật toán, pattern kiến trúc phổ biến) — đừng tái phát minh trong im lặng rồi mới
  biết ngành đã có giải pháp/đã thử và thất bại.

**Không cần khi:** bug có root-cause RÕ MỘT HƯỚNG SỬA DUY NHẤT (đây là "sửa lỗi", không phải "quyết
định") · quyết định thuần nội bộ không có tương đương bên ngoài (vd đặt tên biến, cấu trúc thư mục nội
bộ) · đã research đúng câu hỏi này trong phiên gần đây (đừng lặp vô ích, trích lại kết quả cũ).

**Cách research đủ TIN CẬY để trích vào tài liệu (không phải lướt qua cho có):**
1. Tối thiểu **2-3 nguồn ĐỘC LẬP** (khác tổ chức/tác giả) — một nguồn không đủ để kết luận "ngành làm
   vậy". Ưu tiên theo thứ tự: benchmark/số đo thật > sản phẩm production đã mở mã nguồn > đề xuất/thảo
   luận OSS đang hoạt động > blog cá nhân không kèm số liệu.
2. **Đọc TOÀN VĂN trước khi trích** (`CLAUDE.md` §5.1 "Nguồn" — không ghi nguồn chưa đọc toàn văn) —
   không suy diễn kết luận từ tiêu đề/đoạn trích công cụ tìm kiếm.
3. **Đối chiếu với triệu chứng THẬT đã đo trên dữ liệu của MÌNH** trước khi áp kết luận ngành vào — số đo
   ngành (vd "recall ~50%") là THAM CHIẾU xác nhận hình dạng lỗi giống nhau, KHÔNG phải cam kết sẽ đạt
   cùng con số trên hạ tầng/dữ liệu riêng (đúng tinh thần `CLAUDE.md` §6.8 "root-cause trước khi chỉnh
   tham số" — không suy đoán số ngoài áp thẳng vào số của mình).
4. Ghi **ngày tra cứu** cạnh mỗi nguồn — trang web đổi nội dung hoặc biến mất, không bất biến như commit
   SHA.

**Ghi kết quả ở đâu (L2 SSOT — một nơi, không rải):**
- Chưa đủ để chốt quyết định → **comment trên chính Issue `decision-needed`** (không viết file riêng) —
  Issue vẫn là nguồn việc-đang-mở duy nhất.
- Đã đủ để chốt → mục **"Nguồn tham khảo ngoài"** trong ADR khi merge (`templates/adr-log.md`) — thêm dòng
  link + ngày tra cứu ngay cạnh phương án được chọn/loại trong bảng "Phương án đã xem xét", không tách
  thành mục riêng biệt khỏi lý do.

## 9. Đặt tên trong code — LUÔN tiếng Anh (bất kể ngôn ngữ tài liệu)

**Tiếng Anh, không ngoại lệ:** tên biến · hàm · class · module/package · tên **file và thư mục** · test ·
đơn vị nghiệm thu (`acceptance/<id>-<english-slug>.sh`) · slug nhánh (`agent/<id>-<english-slug>`) · tên
file plan (`YYYY-MM-DD-<english-feature>.md`) · khoá config/biến môi trường · tên cột/bảng DB · route API.

**Theo O9 (`CLAUDE.md` §11, ngôn ngữ tài liệu), KHÔNG bị luật này ép:** văn xuôi tài liệu · comment ·
chuỗi hiển thị cho người dùng/thông báo lỗi · mô tả commit/PR/Issue.

**Thuật ngữ nghiệp vụ tiếng Việt** (không có từ tiếng Anh tương đương rõ ràng) → **đặt tên tiếng Anh MỘT
lần ở Glossary** (cột "Tên trong code (EN)"), code dùng đúng tên đó. Không tự dịch mỗi chỗ một kiểu: đó là
vi phạm L2, cùng khái niệm có 3 tên. Không dùng tiếng Việt bỏ dấu (`tinhTien`, `hoa_don.py`): máy không
phân biệt được nó với tiếng Anh, người đọc không phải người Việt thì không đọc được.

**Ép bằng máy** (`check.sh --naming`, nằm trong `--all` và hook `pre-push`): tên file/thư mục được track và
tên nhánh hiện tại phải **chỉ gồm ký tự ASCII**. **Không** bắt được: tiếng Việt bỏ dấu, định danh trong code
(mỗi ngôn ngữ một parser) ⇒ phần đó là kỷ luật + `/code-review` (G4): gặp tên không phải tiếng Anh thì là
finding, sửa hoặc bác bỏ kèm lý do.

## 10. Việc chạy nền — không vòng chờ, dọn sạch trước khi báo "xong"

**Chờ lệnh của chính mình:** chạy CHÍNH lệnh dài ở chế độ nền (`run_in_background`) rồi đợi thông báo hoàn
tất. **Không** viết vòng thăm dò (`until …; do sleep …; done`, `while …; sleep …`) để chờ lệnh mình vừa chạy:
vòng chờ là một tác vụ nền riêng, không tự dừng khi lệnh gốc lỗi hay treo, và lấp đầy danh sách tác vụ nền
của người dùng.

**Ngoại lệ — trạng thái bên ngoài mà harness không báo được** (máy chủ lên lại sau khi khởi động, dịch vụ
khoẻ lại, CI, triển khai): được dùng vòng chờ, nhưng **luôn có hạn**:
`timeout 300 bash -c 'until curl -fsS <url>/health; do sleep 5; done'`. Hết hạn ⇒ báo lỗi, không chờ mãi.

**Trước khi báo "xong" / gửi báo cáo cuối:** dừng mọi tác vụ nền mình đã mở (`TaskStop`), không để gì ở
trạng thái "đang chạy". Cố ý để lại tác vụ nào thì nói rõ trong báo cáo: tác vụ gì, vì sao, ai dừng.

**Người điều phối:** đưa luật này vào brief chung giao cho agent con. Agent đang chạy với brief cũ không tự
biết luật mới, nên gửi thêm cho nó hoặc áp từ lượt giao việc sau.

*Tiền lệ (datalens-agent, 2026-11-24):* danh sách tác vụ nền của người dùng còn "Wait for push to finish"
(2 giờ), "Wait for acceptance and pytest runs" (1 giờ 47 phút), "Wait for push and PR creation" (1 giờ 27
phút)… Đó là các vòng chờ agent con viết để chờ chính lệnh của mình, chạy song song với lệnh thật và
không được dọn khi agent đã báo cáo.

## 11. Điều phối nhiều agent — tối ưu token, chất lượng, tốc độ

Áp khi một người điều phối (người hoặc agent) giao việc cho nhiều agent con chạy song song (O7-A). Sáu luật, xếp
theo lợi ích trên công sức:

1. **Phép kiểm rẻ mà làm đỏ nhánh nền thì vào cổng nhanh.** Phép kiểm nào chạy dưới ~10 giây (tên tiếng Anh
   §9, cú pháp, import, tệp sinh) phải nằm trong `check.sh --fast`/hook `pre-push`, không chỉ trong bộ kiểm thử
   đầy đủ. Agent hay bỏ bộ đầy đủ khi đang lặp; phép kiểm rẻ chỉ nằm ở đó sẽ lọt.
2. **Người điều phối thức theo sự kiện, không theo nhịp dày.** Agent con xong việc tự đánh thức người điều
   phối. Lịch đôn đốc định kỳ chỉ là lưới an toàn: 30–60 phút, không vài phút. Lượt "không có gì mới" vẫn nạp
   lại toàn bộ ngữ cảnh của người điều phối — đó là chi phí lớn nhất của vai điều phối.
3. **Model theo vai.** Agent triển khai (sửa lỗi, lát mới) dùng model rẻ hơn. Agent review độc lập giữ model
   mạnh. Người điều phối giữ model mạnh.
4. **Review theo rủi ro, và review phải CHẠY mã.**
   - Đổi tên, sửa nhỏ, tài liệu: chỉ cổng tất định.
   - Thay đổi lõi, luồng song song, đường dữ liệu người dùng thấy: thêm một agent review **độc lập** (không đưa
     kết luận của người làm), yêu cầu **chạy mã** — dò trên kho câu hỏi/ca có thật, so với nhánh nền, thử đồng
     thời — và chỉ báo lỗi đã tái hiện (tệp:dòng, đầu vào, thực tế vs kỳ vọng).
   - Người điều phối tự chạy lại các phép dò của reviewer trên đầu nhánh đã sửa trước khi gộp (§6).
   - `/code-review` mức thấp của chính người làm không thay được bước này: review chỉ đọc diff vài giây thường
     báo "không có lỗi".
5. **Kiểm thử song song, chọn theo tệp khi đang lặp.** Bộ kiểm thử đầy đủ chạy song song (`pytest -n`,
   `pytest-xdist` ghim phiên bản; kiểm thử không chạy song song được thì đánh dấu và chạy riêng). Trong lúc
   lặp, agent chạy kiểm thử liên quan tới tệp nó sửa; bộ đầy đủ chạy MỘT lần trước khi mở PR và một lần sau khi
   gộp.
6. **Kiểm chất lượng sống theo đợt.** Sau mỗi đợt gộp chạm lõi, người điều phối chạy một vòng N2 (§4.1) — kiểm,
   không đóng băng. Đơn vị nghiệm thu chỉ kiểm đúng ca của Issue; hồi quy ở ca khác chỉ lộ ra ở vòng này.

**Brief chung:** gom luật cho agent con vào MỘT tệp brief (nhánh, cổng, §9, §10, luật trên) và trỏ tới nó;
không chép lại luật vào từng lời giao việc. Agent dừng mà chưa gửi báo cáo cuối ⇒ hỏi trạng thái một lần
(nhánh, commit, cổng đã chạy), không giao lại từ đầu.

*Tiền lệ (datalens-agent, 2026-11-25):* trong một ngày, nhánh nền đỏ hai lần vì một phép kiểm tên 5 giây chỉ
nằm trong bộ kiểm thử 20 phút; hai PR được tự review "không có lỗi" bị reviewer độc lập chạy mã tìm ra lỗi
thật (một PR làm nhiều câu hỏi bình thường bị hỏi lại oan, một PR có 5 lỗi gồm một hồi quy); một hồi quy qua
được cổng nghiệm thu và chỉ lộ ở vòng N2 sau gộp; mỗi việc của agent triển khai tốn 300–400 nghìn token
trên model mạnh nhất; phần lớn lượt đôn đốc định kỳ chỉ trả về "không có gì mới".

