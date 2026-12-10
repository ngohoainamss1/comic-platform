import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from core.autonomous_web_auditor import AutonomousWebAuditor

def test_web_auditor_initialization():
    auditor = AutonomousWebAuditor()
    assert auditor is not None
    assert callable(auditor.audit_page)
