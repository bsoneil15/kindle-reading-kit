#!/usr/bin/env python3
"""Write GrokUsage.xcodeproj. Run from anywhere."""

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "GrokUsage.xcodeproj"


def hid(name: str) -> str:
    return hashlib.sha1(name.encode()).hexdigest()[:24].upper()


SHARED = [
    "Shared/Billing.swift",
    "Shared/GrokAuthFile.swift",
    "Shared/GrokBot.swift",
    "Shared/GrokDate.swift",
    "Shared/Pace.swift",
    "Shared/SnapshotStore.swift",
    "Shared/UsageViews.swift",
]
APP_ONLY = [
    "App/BillingClient.swift",
    "App/GrokBotClient.swift",
    "App/GrokUsageApp.swift",
]
WIDGET_ONLY = ["Widget/GrokUsageWidget.swift"]
TEST_ONLY = ["Tests/UsageTests.swift"]
CONFIGS = [
    "Config/GrokUsage-Info.plist",
    "Config/GrokUsage.entitlements",
    "Config/Widget-Info.plist",
    "Config/Widget.entitlements",
]
APP_SOURCES = SHARED + APP_ONLY
WIDGET_SOURCES = SHARED + WIDGET_ONLY
TEST_SOURCES = [path for path in SHARED if not path.endswith("UsageViews.swift")] + TEST_ONLY

APP = hid("target:app")
WIDGET = hid("target:widget")
TEST = hid("target:test")
PROJECT_ID = hid("project")
APP_PROD = hid("prod:app")
WIDGET_PROD = hid("prod:widget")
TEST_PROD = hid("prod:test")
EMBED = hid("embed-build")
PROXY = hid("proxy:widget")
DEP = hid("dep:widget")


def file_ref(path: str) -> str:
    return hid("ref:" + path)


def build_file(path: str, target: str) -> str:
    return hid(f"build:{target}:{path}")


def file_type(path: str) -> str:
    if path.endswith(".plist"):
        return "text.plist.xml"
    if path.endswith(".entitlements"):
        return "text.plist.entitlements"
    return "sourcecode.swift"


def group_id(name: str) -> str:
    return hid("group:" + name)


GROUPS = {
    "App": APP_ONLY,
    "Shared": SHARED,
    "Widget": WIDGET_ONLY,
    "Tests": TEST_ONLY,
    "Config": CONFIGS,
}


def main() -> None:
    lines: list[str] = []
    add = lines.append
    add("// !$*UTF8*$!")
    add("{")
    add("\tarchiveVersion = 1;")
    add("\tclasses = {")
    add("\t};")
    add("\tobjectVersion = 56;")
    add("\tobjects = {")
    add("")
    add("/* Begin PBXBuildFile section */")
    for target, paths in (("app", APP_SOURCES), ("widget", WIDGET_SOURCES), ("test", TEST_SOURCES)):
        for path in paths:
            name = Path(path).name
            add(
                f"\t\t{build_file(path, target)} /* {name} in Sources */ = {{isa = PBXBuildFile; fileRef = {file_ref(path)} /* {name} */; }};"
            )
    add(
        f"\t\t{EMBED} /* GrokUsageWidget.appex in Embed Foundation Extensions */ = {{isa = PBXBuildFile; fileRef = {WIDGET_PROD} /* GrokUsageWidget.appex */; settings = {{ATTRIBUTES = (CodeSignOnCopy, RemoveHeadersOnCopy, ); }}; }};"
    )
    add("/* End PBXBuildFile section */")
    add("")
    add("/* Begin PBXFileReference section */")
    add(
        f"\t\t{APP_PROD} /* GrokUsage.app */ = {{isa = PBXFileReference; explicitFileType = wrapper.application; includeInIndex = 0; path = GrokUsage.app; sourceTree = BUILT_PRODUCTS_DIR; }};"
    )
    add(
        f'\t\t{WIDGET_PROD} /* GrokUsageWidget.appex */ = {{isa = PBXFileReference; explicitFileType = "wrapper.app-extension"; includeInIndex = 0; path = GrokUsageWidget.appex; sourceTree = BUILT_PRODUCTS_DIR; }};'
    )
    add(
        f"\t\t{TEST_PROD} /* GrokUsageTests.xctest */ = {{isa = PBXFileReference; explicitFileType = wrapper.cfbundle; includeInIndex = 0; path = GrokUsageTests.xctest; sourceTree = BUILT_PRODUCTS_DIR; }};"
    )
    for path in sorted(set(APP_SOURCES + WIDGET_SOURCES + TEST_SOURCES + CONFIGS)):
        name = Path(path).name
        add(
            f"\t\t{file_ref(path)} /* {name} */ = {{isa = PBXFileReference; lastKnownFileType = {file_type(path)}; path = {name}; sourceTree = \"<group>\"; }};"
        )
    add("/* End PBXFileReference section */")
    add("")
    add("/* Begin PBXFrameworksBuildPhase section */")
    for target in ("app", "widget", "test"):
        add(
            f"\t\t{hid('frameworks:'+target)} /* Frameworks */ = {{isa = PBXFrameworksBuildPhase; buildActionMask = 2147483647; files = (); runOnlyForDeploymentPostprocessing = 0; }};"
        )
    add("/* End PBXFrameworksBuildPhase section */")
    add("")
    add("/* Begin PBXGroup section */")
    for name, paths in GROUPS.items():
        children = "\n".join(f"\t\t\t\t{file_ref(path)} /* {Path(path).name} */," for path in paths)
        add(f"\t\t{group_id(name)} /* {name} */ = {{")
        add("\t\t\tisa = PBXGroup;")
        add("\t\t\tchildren = (")
        add(children)
        add("\t\t\t);")
        add(f"\t\t\tpath = {name};")
        add('\t\t\tsourceTree = "<group>";')
        add("\t\t};")
    add(f"\t\t{group_id('Products')} /* Products */ = {{")
    add("\t\t\tisa = PBXGroup;")
    add("\t\t\tchildren = (")
    add(f"\t\t\t\t{APP_PROD} /* GrokUsage.app */,")
    add(f"\t\t\t\t{WIDGET_PROD} /* GrokUsageWidget.appex */,")
    add(f"\t\t\t\t{TEST_PROD} /* GrokUsageTests.xctest */,")
    add("\t\t\t);")
    add("\t\t\tname = Products;")
    add('\t\t\tsourceTree = "<group>";')
    add("\t\t};")
    add(f"\t\t{group_id('root')} = {{")
    add("\t\t\tisa = PBXGroup;")
    add("\t\t\tchildren = (")
    for name in ("App", "Shared", "Widget", "Tests", "Config"):
        add(f"\t\t\t\t{group_id(name)} /* {name} */,")
    add(f"\t\t\t\t{group_id('Products')} /* Products */,")
    add("\t\t\t);")
    add('\t\t\tsourceTree = "<group>";')
    add("\t\t};")
    add("/* End PBXGroup section */")
    add("")
    add("/* Begin PBXNativeTarget section */")
    add(target_block(
        APP,
        "GrokUsage",
        APP_PROD,
        "com.apple.product-type.application",
        [hid("sources:app"), hid("frameworks:app"), hid("embed:phase")],
        [DEP],
        hid("cfglist:app"),
    ))
    add(target_block(
        WIDGET,
        "GrokUsageWidget",
        WIDGET_PROD,
        "com.apple.product-type.app-extension",
        [hid("sources:widget"), hid("frameworks:widget")],
        [],
        hid("cfglist:widget"),
    ))
    add(target_block(
        TEST,
        "GrokUsageTests",
        TEST_PROD,
        "com.apple.product-type.bundle.unit-test",
        [hid("sources:test"), hid("frameworks:test")],
        [],
        hid("cfglist:test"),
    ))
    add("/* End PBXNativeTarget section */")
    add("")
    add("/* Begin PBXProject section */")
    add(f"\t\t{PROJECT_ID} /* Project object */ = {{")
    add("\t\t\tisa = PBXProject;")
    add("\t\t\tattributes = {")
    add("\t\t\t\tBuildIndependentTargetsInParallel = 1;")
    add("\t\t\t\tLastUpgradeCheck = 1600;")
    add("\t\t\t\tTargetAttributes = {")
    for target in (APP, WIDGET, TEST):
        add(f"\t\t\t\t\t{target} = {{ CreatedOnToolsVersion = 16.0; }};")
    add("\t\t\t\t};")
    add("\t\t\t};")
    add(f"\t\t\tbuildConfigurationList = {hid('cfglist:project')} /* Build configuration list for PBXProject */;")
    add('\t\t\tcompatibilityVersion = "Xcode 14.0";')
    add("\t\t\tdevelopmentRegion = en;")
    add("\t\t\thasScannedForEncodings = 0;")
    add("\t\t\tknownRegions = (en, Base);")
    add(f"\t\t\tmainGroup = {group_id('root')};")
    add(f"\t\t\tproductRefGroup = {group_id('Products')} /* Products */;")
    add('\t\t\tprojectDirPath = "";')
    add('\t\t\tprojectRoot = "";')
    add("\t\t\ttargets = (")
    add(f"\t\t\t\t{APP} /* GrokUsage */,")
    add(f"\t\t\t\t{WIDGET} /* GrokUsageWidget */,")
    add(f"\t\t\t\t{TEST} /* GrokUsageTests */,")
    add("\t\t\t);")
    add("\t\t};")
    add("/* End PBXProject section */")
    add("")
    add("/* Begin PBXSourcesBuildPhase section */")
    for target, paths in (("app", APP_SOURCES), ("widget", WIDGET_SOURCES), ("test", TEST_SOURCES)):
        add(f"\t\t{hid('sources:'+target)} /* Sources */ = {{")
        add("\t\t\tisa = PBXSourcesBuildPhase;")
        add("\t\t\tbuildActionMask = 2147483647;")
        add("\t\t\tfiles = (")
        for path in paths:
            add(f"\t\t\t\t{build_file(path, target)} /* {Path(path).name} in Sources */,")
        add("\t\t\t);")
        add("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
        add("\t\t};")
    add("/* End PBXSourcesBuildPhase section */")
    add("")
    add("/* Begin PBXCopyFilesBuildPhase section */")
    add(f"\t\t{hid('embed:phase')} /* Embed Foundation Extensions */ = {{")
    add("\t\t\tisa = PBXCopyFilesBuildPhase;")
    add("\t\t\tbuildActionMask = 2147483647;")
    add('\t\t\tdstPath = "";')
    add("\t\t\tdstSubfolderSpec = 13;")
    add("\t\t\tfiles = (")
    add(f"\t\t\t\t{EMBED} /* GrokUsageWidget.appex in Embed Foundation Extensions */,")
    add("\t\t\t);")
    add('\t\t\tname = "Embed Foundation Extensions";')
    add("\t\t\trunOnlyForDeploymentPostprocessing = 0;")
    add("\t\t};")
    add("/* End PBXCopyFilesBuildPhase section */")
    add("")
    add("/* Begin PBXContainerItemProxy section */")
    add(f"\t\t{PROXY} /* PBXContainerItemProxy */ = {{")
    add("\t\t\tisa = PBXContainerItemProxy;")
    add(f"\t\t\tcontainerPortal = {PROJECT_ID} /* Project object */;")
    add("\t\t\tproxyType = 1;")
    add(f"\t\t\tremoteGlobalIDString = {WIDGET};")
    add("\t\t\tremoteInfo = GrokUsageWidget;")
    add("\t\t};")
    add("/* End PBXContainerItemProxy section */")
    add("")
    add("/* Begin PBXTargetDependency section */")
    add(f"\t\t{DEP} /* PBXTargetDependency */ = {{")
    add("\t\t\tisa = PBXTargetDependency;")
    add(f"\t\t\ttarget = {WIDGET} /* GrokUsageWidget */;")
    add(f"\t\t\ttargetProxy = {PROXY} /* PBXContainerItemProxy */;")
    add("\t\t};")
    add("/* End PBXTargetDependency section */")
    add("")
    add("/* Begin XCBuildConfiguration section */")
    add(config(hid("cfg:project:debug"), project_settings("Debug")))
    add(config(hid("cfg:project:release"), project_settings("Release")))
    add(config(hid("cfg:app:debug"), app_settings("Debug")))
    add(config(hid("cfg:app:release"), app_settings("Release")))
    add(config(hid("cfg:widget:debug"), widget_settings("Debug")))
    add(config(hid("cfg:widget:release"), widget_settings("Release")))
    add(config(hid("cfg:test:debug"), test_settings("Debug")))
    add(config(hid("cfg:test:release"), test_settings("Release")))
    add("/* End XCBuildConfiguration section */")
    add("")
    add("/* Begin XCConfigurationList section */")
    add(config_list(hid("cfglist:project"), hid("cfg:project:debug"), hid("cfg:project:release"), "PBXProject"))
    add(config_list(hid("cfglist:app"), hid("cfg:app:debug"), hid("cfg:app:release"), "PBXNativeTarget"))
    add(config_list(hid("cfglist:widget"), hid("cfg:widget:debug"), hid("cfg:widget:release"), "PBXNativeTarget"))
    add(config_list(hid("cfglist:test"), hid("cfg:test:debug"), hid("cfg:test:release"), "PBXNativeTarget"))
    add("/* End XCConfigurationList section */")
    add("\t};")
    add(f"\trootObject = {PROJECT_ID} /* Project object */;")
    add("}")
    text = "\n".join(lines) + "\n"
    dest = PROJECT / "project.pbxproj"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text)
    scheme_dir = PROJECT / "xcshareddata" / "xcschemes"
    scheme_dir.mkdir(parents=True, exist_ok=True)
    (scheme_dir / "GrokUsage.xcscheme").write_text(scheme())
    print(dest)


def target_block(tid, name, product, product_type, phases, deps, cfglist):
    phase_lines = "\n".join(f"\t\t\t\t{phase}," for phase in phases)
    dep_lines = "\n".join(f"\t\t\t\t{dep} /* PBXTargetDependency */," for dep in deps)
    return f"""\t\t{tid} /* {name} */ = {{
\t\t\tisa = PBXNativeTarget;
\t\t\tbuildConfigurationList = {cfglist} /* Build configuration list for PBXNativeTarget "{name}" */;
\t\t\tbuildPhases = (
{phase_lines}
\t\t\t);
\t\t\tbuildRules = (
\t\t\t);
\t\t\tdependencies = (
{dep_lines}
\t\t\t);
\t\t\tname = {name};
\t\t\tproductName = {name};
\t\t\tproductReference = {product} /* {name} */;
\t\t\tproductType = "{product_type}";
\t\t}};
"""


def config(cid, settings):
    name = settings["name"]
    body = "\n".join(
        f"\t\t\t\t{key} = {value};" for key, value in settings.items() if key != "name"
    )
    return f"""\t\t{cid} /* {name} */ = {{
\t\t\tisa = XCBuildConfiguration;
\t\t\tbuildSettings = {{
{body}
\t\t\t}};
\t\t\tname = {name};
\t\t}};
"""


def project_settings(name):
    return {
        "name": name,
        "ALWAYS_SEARCH_USER_PATHS": "NO",
        "CLANG_ENABLE_OBJC_ARC": "YES",
        "COPY_PHASE_STRIP": "NO" if name == "Debug" else "YES",
        "DEBUG_INFORMATION_FORMAT": "dwarf" if name == "Debug" else '"dwarf-with-dsym"',
        "ENABLE_NS_ASSERTIONS": "YES" if name == "Debug" else "NO",
        "GCC_OPTIMIZATION_LEVEL": "0" if name == "Debug" else "s",
        "MACOSX_DEPLOYMENT_TARGET": '"14.0"',
        "ONLY_ACTIVE_ARCH": "YES" if name == "Debug" else "NO",
        "SDKROOT": "macosx",
        "SWIFT_ACTIVE_COMPILATION_CONDITIONS": "DEBUG" if name == "Debug" else '""',
        "SWIFT_OPTIMIZATION_LEVEL": '"-Onone"' if name == "Debug" else '"-O"',
        "SWIFT_VERSION": '"5.0"',
    }


def shared_target(name, bundle_id):
    settings = {
        "name": name,
        "CODE_SIGN_STYLE": "Automatic",
        "CURRENT_PROJECT_VERSION": "1",
        "DEVELOPMENT_TEAM": '""',
        "GENERATE_INFOPLIST_FILE": "YES",
        "MARKETING_VERSION": '"0.1.0"',
        "PRODUCT_BUNDLE_IDENTIFIER": bundle_id,
        "PRODUCT_NAME": '"$(TARGET_NAME)"',
        "SWIFT_EMIT_LOC_STRINGS": "YES",
        "SWIFT_VERSION": '"5.0"',
    }
    return settings


def app_settings(name):
    settings = shared_target(name, "com.grokusage.mac")
    settings.update({
        "CODE_SIGN_ENTITLEMENTS": "Config/GrokUsage.entitlements",
        "ENABLE_HARDENED_RUNTIME": "YES",
        "INFOPLIST_FILE": "Config/GrokUsage-Info.plist",
        "INFOPLIST_KEY_LSUIElement": "YES",
        "LD_RUNPATH_SEARCH_PATHS": '"$(inherited) @executable_path/../Frameworks"',
    })
    return settings


def widget_settings(name):
    settings = shared_target(name, "com.grokusage.mac.widget")
    settings.update({
        "CODE_SIGN_ENTITLEMENTS": "Config/Widget.entitlements",
        "INFOPLIST_FILE": "Config/Widget-Info.plist",
        "LD_RUNPATH_SEARCH_PATHS": '"$(inherited) @executable_path/../Frameworks @executable_path/../../../../Frameworks"',
        "SKIP_INSTALL": "YES",
    })
    return settings


def test_settings(name):
    settings = shared_target(name, "com.grokusage.mac.tests")
    settings.update({
        "BUNDLE_LOADER": '""',
        "GENERATE_INFOPLIST_FILE": "YES",
        "LD_RUNPATH_SEARCH_PATHS": '"$(inherited) @executable_path/../Frameworks @loader_path/../Frameworks"',
        "TEST_HOST": '""',
    })
    return settings


def config_list(lid, debug, release, kind):
    return f"""\t\t{lid} /* Build configuration list for {kind} */ = {{
\t\t\tisa = XCConfigurationList;
\t\t\tbuildConfigurations = (
\t\t\t\t{debug} /* Debug */,
\t\t\t\t{release} /* Release */,
\t\t\t);
\t\t\tdefaultConfigurationIsVisible = 0;
\t\t\tdefaultConfigurationName = Release;
\t\t}};
"""


def scheme() -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Scheme
   LastUpgradeVersion = "1600"
   version = "1.7">
   <BuildAction
      parallelizeBuildables = "YES"
      buildImplicitDependencies = "YES">
      <BuildActionEntries>
         <BuildActionEntry
            buildForTesting = "YES"
            buildForRunning = "YES"
            buildForProfiling = "YES"
            buildForArchiving = "YES"
            buildForAnalyzing = "YES">
            <BuildableReference
               BuildableIdentifier = "primary"
               BlueprintIdentifier = "{APP}"
               BuildableName = "GrokUsage.app"
               BlueprintName = "GrokUsage"
               ReferencedContainer = "container:GrokUsage.xcodeproj">
            </BuildableReference>
         </BuildActionEntry>
      </BuildActionEntries>
   </BuildAction>
   <TestAction
      buildConfiguration = "Debug"
      selectedDebuggerIdentifier = "Xcode.DebuggerFoundation.Debugger.LLDB"
      selectedLauncherIdentifier = "Xcode.DebuggerFoundation.Launcher.LLDB"
      shouldUseLaunchSchemeArgsEnv = "YES">
      <Testables>
         <TestableReference
            skipped = "NO">
            <BuildableReference
               BuildableIdentifier = "primary"
               BlueprintIdentifier = "{TEST}"
               BuildableName = "GrokUsageTests.xctest"
               BlueprintName = "GrokUsageTests"
               ReferencedContainer = "container:GrokUsage.xcodeproj">
            </BuildableReference>
         </TestableReference>
      </Testables>
   </TestAction>
   <LaunchAction
      buildConfiguration = "Debug"
      selectedDebuggerIdentifier = "Xcode.DebuggerFoundation.Debugger.LLDB"
      selectedLauncherIdentifier = "Xcode.DebuggerFoundation.Launcher.LLDB"
      launchStyle = "0"
      useCustomWorkingDirectory = "NO"
      ignoresPersistentStateOnLaunch = "NO"
      debugDocumentVersioning = "YES"
      debugServiceExtension = "internal"
      allowLocationSimulation = "YES">
      <BuildableProductRunnable
         runnableDebuggingMode = "0">
         <BuildableReference
            BuildableIdentifier = "primary"
            BlueprintIdentifier = "{APP}"
            BuildableName = "GrokUsage.app"
            BlueprintName = "GrokUsage"
            ReferencedContainer = "container:GrokUsage.xcodeproj">
         </BuildableReference>
      </BuildableProductRunnable>
   </LaunchAction>
   <ProfileAction
      buildConfiguration = "Release"
      shouldUseLaunchSchemeArgsEnv = "YES"
      savedToolIdentifier = ""
      useCustomWorkingDirectory = "NO"
      debugDocumentVersioning = "YES">
      <BuildableProductRunnable
         runnableDebuggingMode = "0">
         <BuildableReference
            BuildableIdentifier = "primary"
            BlueprintIdentifier = "{APP}"
            BuildableName = "GrokUsage.app"
            BlueprintName = "GrokUsage"
            ReferencedContainer = "container:GrokUsage.xcodeproj">
         </BuildableReference>
      </BuildableProductRunnable>
   </ProfileAction>
   <AnalyzeAction
      buildConfiguration = "Debug">
   </AnalyzeAction>
   <ArchiveAction
      buildConfiguration = "Release"
      revealArchiveInOrganizer = "YES">
   </ArchiveAction>
</Scheme>
"""


if __name__ == "__main__":
    main()
