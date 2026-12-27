# NT548.R12 — Lab 01. Hạ tầng AWS với Terraform và CloudFormation

Nhóm 4 dựng cùng một mạng bằng hai bộ mã độc lập, rồi dùng chung một chương trình kiểm thử trên AWS. Hai lượt ngày 14/12/2026 đều xác nhận đường SSH qua EC2 public và địa chỉ ra Internet của EC2 private.

[Báo cáo Word](docs/Lab01_NT548_Nhom04.docx) · [Bản PDF](docs/Lab01_NT548_Nhom04.pdf) · [Hướng dẫn triển khai và thu hồi](docs/AWS.md) · [Nhật ký đã lọc](evidence/)

## Xem kết quả trong một phút

Chạy từ thư mục gốc với Python 3.10 trở lên. Lệnh đầu đọc tệp do nhóm lưu, không gọi AWS. Kết quả hợp lệ có hai dòng `10/10` và một dòng xác nhận đã dọn tài nguyên. Có thể đối chiếu với [danh sách job và SHA gốc](evidence/runs.json).

```bash
python tests/check_evidence.py
```

| Yêu cầu | Cài đặt | Cách kiểm tra |
|---|---|---|
| VPC, subnet, IGW, nhóm mặc định | [network](terraform/modules/network/main.tf) và [security](cloudformation/modules/security.yml) | VPC `10.54.0.0/16`, hai subnet `/24`, IGW gắn đúng VPC, default SG rỗng hai chiều. |
| Định tuyến | [Network stack](cloudformation/modules/network.yml) | Xác nhận liên kết subnet, trạng thái tuyến và đúng loại gateway cho từng bảng. |
| NAT Gateway | [Bộ kiểm tra chung](scripts/verify.py) | IP mà dịch vụ HTTPS quan sát từ máy private trùng EIP của NAT. |
| EC2 | [compute](terraform/modules/compute/main.tf) và [Compute stack](cloudformation/modules/compute.yml) | Kiểm chứng placement, IMDSv2, banner SSH và đăng nhập thực từ máy thử. |
| Security Groups | [security](terraform/modules/security/main.tf) | Chỉ một IPv4 `/32` được vào public qua SSH và private chỉ nhận từ public SG. |

```mermaid
flowchart LR
  Client["Máy kiểm thử /32"] -->|SSH| Bastion["EC2 public"]
  Bastion -->|SSH qua IP nội bộ| Private["EC2 private"]
  Private -->|HTTPS| NAT["NAT Gateway + EIP"]
  NAT --> IGW["Internet Gateway"]
  Bastion -->|HTTPS| IGW
  IGW --> Internet
```

## Kiểm tra mã trước khi tạo tài nguyên

Cần Terraform 1.12.2, Python 3.12, Docker và kết nối tới kho provider, PyPI và image. Khởi tạo trong môi trường Python riêng. Năm test Terraform dùng mock provider. [topology.tftest.hcl](terraform/tests/topology.tftest.hcl) kiểm tra vùng mặc định và yêu cầu biến `operator_cidr` bác bỏ `0.0.0.0/0`. [modules.tftest.hcl](terraform/tests/modules.tftest.hcl) kiểm tra CIDR, hai tuyến mặc định, vị trí NAT Gateway, nguồn SSH, nhóm mặc định rỗng, IPv4 công khai, IMDSv2 và mã hóa ổ đĩa. Kết nối thật chỉ được xác nhận bằng `verify.py` trên AWS.

```bash
python -m pip install cfn-lint==1.63.0
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform init -backend=false -input=false -lockfile=readonly
terraform -chdir=terraform validate
terraform -chdir=terraform test
cfn-lint -t cloudformation/template.yml cloudformation/modules/*.yml
python scripts/checkov.py
```

[Workflow kiểm tra](.github/workflows/validate.yml) chạy khi push lên `main`, khi mở pull request hoặc khi chạy bằng tay. Nó không tạo tài nguyên. Từ ngày 25/12/2026, Checkov chạy toàn bộ chính sách Terraform. Sáu chính sách được bỏ qua, lý do ghi trong [checkov.py](scripts/checkov.py). Lượt AWS ngày 14/12/2026 chỉ chọn ba chính sách `CKV_AWS_24`, `CKV_AWS_79` và `CKV_AWS_8`, với tám kết quả đạt trên các tài nguyên liên quan.

## Triển khai có kiểm soát

1. Mở [docs/AWS.md](docs/AWS.md), kiểm tra profile, ngân sách và quyền trước khi chọn Terraform hoặc CloudFormation. Mỗi phương án chạy trên mạng riêng. Chi phí phát sinh khi tạo tài nguyên.
2. Sau khi hai máy sẵn sàng trong SSM, chạy [verify.py](scripts/verify.py) với outputs của đúng lượt. Khi chạy riêng, script ghi tám dòng PASS. Hai dòng đăng nhập SSH chỉ có khi đặt cả `LAB_OPERATOR_INSTANCE` và `LAB_OPERATOR_GROUP`, nên báo cáo ghi đủ mười. Chỉ đặt biến thứ nhất thì script dừng với `KeyError`. Đọc hướng dẫn về hai phiên đăng nhập từ máy thử trong [docs/AWS.md](docs/AWS.md). Không hạ mức giới hạn SSH để xử lý lỗi.
3. Đối chiếu kết quả và dọn mạng theo đúng công cụ. Chờ NAT được xóa và kiểm tra EIP trước khi chuyển phương án. Giữ state, khóa và thông tin tài khoản ngoài Git.

## Nguồn minh chứng

| Lượt ở repo đồ án | Dữ liệu đi kèm | Kết quả |
|---|---|---|
| [Terraform](https://github.com/duytran2525/nt548-8d-copilot/actions/runs/49240801353) | [terraform.json](evidence/terraform.json) | 23 tài nguyên tạo, 23 hủy, 10/10 phép kiểm mạng. |
| [CloudFormation](https://github.com/duytran2525/nt548-8d-copilot/actions/runs/49241362669) | [cloudformation.json](evidence/cloudformation.json) | Taskcat tạo được stack, 10/10 phép kiểm mạng, đã xóa stack cha và con. |
| [Terraform, lượt lỗi](https://github.com/duytran2525/nt548-8d-copilot/actions/runs/49239075438) | [runs.json](evidence/runs.json) | SSH từ runner tới EC2 public hết thời gian chờ ở bước apply. Nhóm thu hồi đủ 23 tài nguyên, rồi thêm máy khách SSH dùng một lần cho các lượt sau. |
| [Kiểm kê](https://github.com/duytran2525/nt548-8d-copilot/actions/runs/49243316978) | [preflight.json](evidence/preflight.json) | Không còn VPC và EC2 của lab tại thời điểm kiểm kê. |

Bản tách lấy mã hạ tầng từ [thư mục Lab 1 của nhóm](https://github.com/duytran2525/nt548-8d-copilot/tree/13a867d628d692a778716adcf7db0bd21ace97d9/labs/01). Các lượt AWS diễn ra trước khi tách repo. [Lịch sử gốc của mã Lab 1](https://github.com/duytran2525/nt548-8d-copilot/commits/13a867d628d692a778716adcf7db0bd21ace97d9/labs/01) gồm tám commit từ ngày 01/12 đến 14/12/2026. Repo này được tách ngày 24/12/2026. Chương trình kiểm tra cục bộ chỉ đối chiếu bằng chứng đã lưu.
