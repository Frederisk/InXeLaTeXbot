import unittest
from subprocess import DEVNULL, STDOUT, TimeoutExpired
from unittest.mock import Mock, patch
from src.PreambleManager import PreambleManager
from src.ResourceManager import ResourceManager

class PreambleManagerTest(unittest.TestCase):

    def setUp(self):
        self.resourceManager = ResourceManager()
        self.sut = PreambleManager(self.resourceManager)

    def testValidatePreamble(self):
        self.assertEqual(self.sut.validatePreamble(self.sut.getDefaultPreamble()), (True, ""))

        incorrect_preamble=r"\documentclass[12pt]{article}\usepackage{mathbb}"
        self.assertEqual(self.sut.validatePreamble(incorrect_preamble), (False, self.resourceManager.getString("preamble_invalid")+"\n! LaTeX Error: File `mathbb.sty' not found.\n"))
        
        too_long_preamble=Mock()
        too_long_preamble.__len__ = Mock(return_value = self.resourceManager.getNumber("max_preamble_length")+1)
        message = self.resourceManager.getString("preamble_too_long")%self.resourceManager.getNumber("max_preamble_length")
        self.assertEqual(self.sut.validatePreamble(too_long_preamble), (False, message))

    @patch("src.PreambleManager.check_output")
    def testValidatePreambleUsesXeLaTeXOptions(self, mock_check_output):
        mock_check_output.return_value = b""

        self.assertEqual(self.sut.validatePreamble(self.sut.getDefaultPreamble()), (True, ""))

        xelatex_call = mock_check_output.call_args_list[0]
        self.assertEqual(xelatex_call.args[0], [
            "xelatex",
            "-interaction=nonstopmode",
            "-no-pdf",
            "-halt-on-error",
            "-output-directory",
            "./build",
            "./build/validate_preamble.tex",
        ])
        self.assertEqual(xelatex_call.kwargs["stderr"], STDOUT)
        self.assertEqual(xelatex_call.kwargs["stdin"], DEVNULL)
        self.assertEqual(xelatex_call.kwargs["timeout"], self.sut.PREAMBLE_VALIDATION_TIMEOUT)

    @patch("src.PreambleManager.check_output")
    def testValidatePreambleHandlesTimeout(self, mock_check_output):
        mock_check_output.side_effect = [TimeoutExpired(["xelatex"], 60), b""]

        expected_message = self.resourceManager.getString("preamble_timeout") % 60
        self.assertEqual(
            self.sut.validatePreamble(self.sut.getDefaultPreamble()),
            (False, expected_message),
        )
        
if __name__ == '__main__':
    unittest.main()
    
