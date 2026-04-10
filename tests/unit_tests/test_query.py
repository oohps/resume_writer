"""
Unit tests for resume_writer/src/query.py
"""
import sys
import os
from unittest.mock import MagicMock, patch

# Add the src directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src'))

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage


class TestQueryAgent:
    """Test cases for Query_Agent class."""

    def test_initialization(self):
        """Test that Query_Agent initializes correctly."""
        with patch('langchain.chat_models.init_chat_model') as mock_init:
            mock_model = MagicMock()
            mock_init.return_value = mock_model

            # Import inside the patch context to ensure the patch is applied
            from query import Query_Agent
            agent = Query_Agent()

            # Verify init_chat_model was called with expected arguments
            mock_init.assert_called_once_with(model="deepseek-chat")
            # Verify model attribute is set
            assert agent.model == mock_model

    def test_call_model_with_empty_state(self):
        """Test call_model with minimal state."""
        with patch('langchain.chat_models.init_chat_model') as mock_init:
            mock_model = MagicMock()
            mock_init.return_value = mock_model

            from query import Query_Agent
            agent = Query_Agent()

            # Create a mock AI message
            mock_ai_message = AIMessage(content="Mocked AI response")
            mock_model.invoke.return_value = mock_ai_message

            # Prepare initial state
            initial_state = {
                "resume": {},
                "missing_fields": ["name", "email"],
                "messages": []
            }

            # Call the method
            result_state = agent.call_model(initial_state)

            # Verify model.invoke was called with correct arguments
            assert mock_model.invoke.call_count == 1
            call_args = mock_model.invoke.call_args[0][0]
            # Should have a SystemMessage followed by any existing messages
            assert len(call_args) == 1  # Only SystemMessage since messages was empty
            assert isinstance(call_args[0], SystemMessage)

            # Verify the SystemMessage content contains the prompt with formatted resume and missing_fields
            system_message_content = call_args[0].content
            assert "Mocked AI response" not in system_message_content  # Should not contain AI response
            assert "姓名" in system_message_content  # Chinese prompt
            assert "邮箱" in system_message_content

            # Verify result state contains updated messages
            assert "messages" in result_state
            messages = result_state["messages"]
            assert len(messages) == 2  # AI message + HumanMessage placeholder
            assert messages[0] == mock_ai_message
            assert isinstance(messages[1], HumanMessage)
            assert messages[1].content == "User:"

            # Verify original state fields are preserved
            assert result_state["resume"] == {}
            assert result_state["missing_fields"] == ["name", "email"]

    def test_call_model_with_existing_messages(self):
        """Test call_model when state already has conversation history."""
        with patch('langchain.chat_models.init_chat_model') as mock_init:
            mock_model = MagicMock()
            mock_init.return_value = mock_model

            from query import Query_Agent
            agent = Query_Agent()

            # Create a mock AI message
            mock_ai_message = AIMessage(content="Another AI response")
            mock_model.invoke.return_value = mock_ai_message

            # Prepare state with existing messages
            existing_messages = [
                HumanMessage(content="Hello"),
                AIMessage(content="Hi there!")
            ]
            initial_state = {
                "resume": {"name": "John"},
                "missing_fields": ["email"],
                "messages": existing_messages.copy()
            }

            # Call the method
            result_state = agent.call_model(initial_state)

            # Verify model.invoke was called with correct arguments
            assert mock_model.invoke.call_count == 1
            call_args = mock_model.invoke.call_args[0][0]
            # Should have SystemMessage + existing messages
            assert len(call_args) == 3  # SystemMessage + 2 existing messages
            assert isinstance(call_args[0], SystemMessage)
            assert call_args[1] == existing_messages[0]
            assert call_args[2] == existing_messages[1]

            # Verify result state contains all messages
            assert "messages" in result_state
            messages = result_state["messages"]
            assert len(messages) == 4  # existing (2) + AI response + HumanMessage placeholder
            assert messages[0] == existing_messages[0]
            assert messages[1] == existing_messages[1]
            assert messages[2] == mock_ai_message
            assert isinstance(messages[3], HumanMessage)

            # Verify resume and missing_fields are unchanged
            assert result_state["resume"] == {"name": "John"}
            assert result_state["missing_fields"] == ["email"]

    def test_call_model_with_resume_data(self):
        """Test call_model when resume has data."""
        with patch('langchain.chat_models.init_chat_model') as mock_init:
            mock_model = MagicMock()
            mock_init.return_value = mock_model

            from query import Query_Agent
            agent = Query_Agent()

            mock_ai_message = AIMessage(content="AI response")
            mock_model.invoke.return_value = mock_ai_message

            # Resume with some data
            resume_data = {
                "name": "张三",
                "email": "zhangsan@example.com",
                "education": [
                    {"school": "清华大学", "degree": "本科"}
                ]
            }
            initial_state = {
                "resume": resume_data,
                "missing_fields": ["phone", "experience"],
                "messages": []
            }

            result_state = agent.call_model(initial_state)

            # Verify the SystemMessage contains formatted resume
            call_args = mock_model.invoke.call_args[0][0]
            system_message_content = call_args[0].content
            assert "张三" in system_message_content
            assert "清华大学" in system_message_content
            assert "phone" in system_message_content or "手机号" in system_message_content

            # Verify state preserved
            assert result_state["resume"] == resume_data
            assert result_state["missing_fields"] == ["phone", "experience"]