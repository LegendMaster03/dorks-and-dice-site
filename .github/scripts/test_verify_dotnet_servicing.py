import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("verify", Path(__file__).with_name("verify-dotnet-servicing.py"))
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


def metadata(patch=16):
    version = f"10.0.{patch}"
    return {
        "channel-version": "10.0",
        "support-phase": "active",
        "latest-release": version,
        "latest-runtime": version,
        "latest-sdk": "10.0.405",
        "releases": [{
            "release-version": version,
            "runtime": {"version": version},
            "aspnetcore-runtime": {"version": version},
            "sdks": [{"version": "10.0.405"}],
        }],
    }


def output(core="10.0.16", asp="10.0.16"):
    return f"Microsoft.NETCore.App {core} [/dotnet]\nMicrosoft.AspNetCore.App {asp} [/dotnet]\n"


class ServicingTests(unittest.TestCase):
    def test_current_versions(self):
        expected, sdk = verify.expected_versions(metadata())
        self.assertEqual(sdk, "10.0.405")
        verify.verify_runtimes(output(), expected)

    def test_future_release_replaces_previous_baseline(self):
        expected, _ = verify.expected_versions(metadata(17))
        verify.verify_runtimes(output("10.0.17", "10.0.17"), expected)
        with self.assertRaises(ValueError):
            verify.verify_runtimes(output(), expected)

    def test_nonmatching_images(self):
        expected, _ = verify.expected_versions(metadata())
        for sample in (
            output("10.0.15"), output(asp="10.0.15"), output("10.0.17", "10.0.17"),
            output("10.0.16-preview"), output("11.0.0", "11.0.0"),
            "Microsoft.NETCore.App 10.0.16 [/dotnet]\n",
            output() + "Microsoft.NETCore.App 10.0.15 [/dotnet]\n",
            "",
        ):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                verify.verify_runtimes(sample, expected)

    def test_invalid_metadata(self):
        cases = [metadata(15), {}]
        for key, value in (("support-phase", "eol"), ("channel-version", "11.0"),
                           ("latest-release", "10.0.17"), ("latest-runtime", "10.0.15"),
                           ("latest-sdk", "10.0.404")):
            bad = copy.deepcopy(metadata())
            bad[key] = value
            cases.append(bad)
        for sample in cases:
            with self.subTest(sample=sample), self.assertRaises((ValueError, KeyError)):
                verify.expected_versions(sample)


if __name__ == "__main__":
    unittest.main()
