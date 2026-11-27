"""Cấu hình chung cho pytest.

Gói gia_nha không được cài bằng pip, nên đưa src/ vào sys.path
để các tệp kiểm thử import được gia_nha. pytest tự nạp tệp này
trước mọi tệp kiểm thử.
"""
import sys
from pathlib import Path

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"

if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))