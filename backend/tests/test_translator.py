import unittest
from unittest.mock import patch, MagicMock
from typing import Any, cast
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from core.translator import InternalTranslator

class TestInternalTranslator(unittest.TestCase):
    @patch('core.translator.AutoTokenizer')
    @patch('core.translator.AutoModelForSeq2SeqLM')
    @patch('core.translator.torch.cuda.is_available')
    def test_singleton_and_loading(self, mock_cuda, mock_model_class, mock_tokenizer_class):
        mock_cuda.return_value = False

        t1 = InternalTranslator()
        t2 = InternalTranslator()
        self.assertIs(t1, t2)

        t1.model = None
        t1.current_model_name = None
        t1.device = None

        mock_model = MagicMock()
        mock_model.to.return_value = mock_model
        mock_tokenizer = MagicMock()
        mock_model_class.from_pretrained.return_value = mock_model
        mock_tokenizer_class.from_pretrained.return_value = mock_tokenizer

        t1._load_model()

        self.assertTrue(mock_model_class.from_pretrained.called)
        self.assertTrue(mock_tokenizer_class.from_pretrained.called)
        self.assertEqual(t1._get_device(), "cpu")

    @patch('core.translator.InternalTranslator._load_model')
    def test_translation_logic(self, mock_load):
        translator = InternalTranslator()
        mock_model = MagicMock()
        mock_tokenizer = MagicMock()
        translator.model = cast(Any, mock_model)
        translator.tokenizer = cast(Any, mock_tokenizer)
        translator.device = "cpu"

        mock_inputs = MagicMock()
        mock_inputs.to.return_value = mock_inputs
        mock_tokenizer.return_value = mock_inputs
        mock_tokenizer.src_lang = None
        mock_tokenizer.convert_tokens_to_ids.return_value = 123
        mock_tokenizer.batch_decode.return_value = ["Ciao mondo"]
        mock_model.generate.return_value = MagicMock()

        result = translator.translate("Hello world", "Italian")

        self.assertEqual(result, "Ciao mondo")
        mock_model.generate.assert_called()

if __name__ == '__main__':
    unittest.main()