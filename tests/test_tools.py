# tests/test_tools.py
import pytest
from unittest.mock import MagicMock
from src.tools.get_menu import get_menu
from src.tools.calc_order import calc_order
from src.tools.calc_total import calc_total
from src.tools.estimate_delivery import estimate_delivery
from src.agent.agent import ReActAgent

def test_get_menu_pho_ha_noi():
    result = get_menu("Phở Hà Nội")
    assert "Phở bò" in result
    assert "55,000" in result

def test_get_menu_com_tam():
    result = get_menu("Cơm Tấm Sài Gòn")
    assert "Cơm tấm sườn" in result

def test_get_menu_not_found():
    result = get_menu("Nhà hàng ABC")
    assert "không tìm thấy" in result.lower()

def test_calc_order_single_item():
    result = calc_order("Phở Hà Nội", ["Phở bò"], [2])
    assert "110,000" in result

def test_calc_order_multiple_items():
    result = calc_order("Phở Hà Nội", ["Phở bò", "Nước ngọt"], [1, 2])
    assert "75,000" in result

def test_calc_order_item_not_found():
    result = calc_order("Phở Hà Nội", ["Bún bò"], [1])
    assert "không có" in result.lower()

def test_delivery_same_district():
    result = estimate_delivery("Phở Hà Nội", "Quận 1")
    assert "15,000" in result

def test_delivery_far():
    result = estimate_delivery("Phở Hà Nội", "Bình Dương")
    assert "25,000" in result

def test_delivery_restaurant_not_found():
    result = estimate_delivery("ABC", "Quận 1")
    assert "không tìm thấy" in result.lower()

def test_calc_total_two_numbers():
    result = calc_total("110000, 15000")
    assert "125,000" in result

def test_calc_total_three_numbers():
    result = calc_total("60000, 25000, 10000")
    assert "95,000" in result

def test_agent_returns_final_answer():
    mock_llm = MagicMock()
    mock_llm.model_name = "gpt-4o"
    mock_llm.generate.return_value = {
        "content": "Final Answer: Menu Phở Hà Nội gồm Phở bò 55,000đ",
        "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
        "latency_ms": 100
    }
    tools = [
        {"name": "get_menu", "description": "Lấy menu nhà hàng", "fn": lambda args: get_menu(args)},
    ]
    agent = ReActAgent(llm=mock_llm, tools=tools)
    result = agent.run("Menu Phở Hà Nội gồm gì?")
    assert result != "Not implemented. Fill in the TODOs!"
    assert len(result) > 0

def test_agent_calls_tool_and_returns_answer():
    mock_llm = MagicMock()
    mock_llm.model_name = "gpt-4o"
    # First call: LLM trả về Action
    # Second call: LLM trả về Final Answer
    mock_llm.generate.side_effect = [
        {
            "content": 'Thought: Tôi cần tra menu.\nAction: get_menu(Phở Hà Nội)',
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            "latency_ms": 100
        },
        {
            "content": "Final Answer: Menu Phở Hà Nội có Phở bò 55,000đ",
            "usage": {"prompt_tokens": 20, "completion_tokens": 30, "total_tokens": 50},
            "latency_ms": 100
        }
    ]
    tools = [
        {"name": "get_menu", "description": "Lấy menu nhà hàng", "fn": lambda args: get_menu(args)},
    ]
    agent = ReActAgent(llm=mock_llm, tools=tools)
    result = agent.run("Menu Phở Hà Nội gồm gì?")
    assert "Phở" in result or len(result) > 0
    assert mock_llm.generate.call_count == 2
