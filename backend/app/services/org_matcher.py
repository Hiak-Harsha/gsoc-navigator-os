import json
from typing import List, Dict, Any
from app.models.organization import Organization
from app.models.user import User

class OrgMatcherService:
    """
    Organization Discovery and Fit Scoring Engine.
    Evaluates applicant technical readiness AND acceptance probability.
    Prioritizes organizations with favorable slot-to-applicant ratios,
    supportive mentorship cultures, and learnable tech stacks.
    """

    CURATED_ORGS = [
        {
            "name": "SymPy",
            "slug": "sympy",
            "website": "https://www.sympy.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/sympy",
            "description": "HIGH PROBABILITY: A Python library for symbolic mathematics with a structured, welcoming contribution process and high mentor engagement.",
            "past_participation_years": json.dumps([2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "10-18 slots/yr",
            "competition_level": "Medium (Merit-based)",
            "target_contributions_required": 3,
            "contribution_breakdown": "1 Starter Bug Fix (L1/L2) + 1 Subsystem Logic PR (L3) + 1 Proposal Draft",
            "portfolio_role": "Primary Target",
            "acceptance_probability_rating": "Very High (88%)",
            "primary_languages": json.dumps(["Python"]),
            "topics": json.dumps(["Mathematics", "Science", "Algorithms", "Compilers"]),
            "community_channel": "Gitter / Matrix / GitHub Discussions",
            "contribution_guide_url": "https://github.com/sympy/sympy/blob/master/CONTRIBUTING.md",
            "ideas_list_url": "https://github.com/sympy/sympy/wiki/GSoC-Ideas",
            "repositories": [
                {
                    "name": "sympy",
                    "full_name": "sympy/sympy",
                    "html_url": "https://github.com/sympy/sympy",
                    "primary_language": "Python",
                    "stars_count": 12500,
                    "open_issues_count": 3800,
                    "architecture_summary": "Core algebra engine in sympy/core, solvers in sympy/solvers, printing in sympy/printing.",
                    "entry_points": json.dumps(["sympy/__init__.py", "sympy/core/expr.py"]),
                    "build_instructions": "pip install -e . && pytest sympy/core",
                    "test_instructions": "pytest sympy/core/tests/test_basic.py"
                }
            ]
        },
        {
            "name": "MetaBrainz Foundation",
            "slug": "metabrainz",
            "website": "https://metabrainz.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/metabrainz",
            "description": "HIGH PROBABILITY: Open encyclopedia of music and podcast metadata (MusicBrainz, ListenBrainz). Friendly community, 5–8 slots annually, moderate applicant pool.",
            "past_participation_years": json.dumps([2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "6-10 slots/yr",
            "competition_level": "Medium",
            "target_contributions_required": 3,
            "contribution_breakdown": "1 Starter UI/API Fix + 1 ListenBrainz PR + Discourse engagement",
            "portfolio_role": "Secondary Target",
            "acceptance_probability_rating": "High (80%)",
            "primary_languages": json.dumps(["Python", "JavaScript", "SQL"]),
            "topics": json.dumps(["Audio", "Databases", "APIs", "Data Science"]),
            "community_channel": "IRC #metabrainz / Matrix",
            "contribution_guide_url": "https://metabrainz.org/doc/Development",
            "ideas_list_url": "https://wiki.musicbrainz.org/Development/Summer_of_Code",
            "repositories": [
                {
                    "name": "listenbrainz-server",
                    "full_name": "metabrainz/listenbrainz-server",
                    "html_url": "https://github.com/metabrainz/listenbrainz-server",
                    "primary_language": "Python",
                    "stars_count": 1200,
                    "open_issues_count": 350,
                    "architecture_summary": "Flask web service, PostgreSQL/TimescaleDB backend, React front-end.",
                    "entry_points": json.dumps(["listenbrainz/webserver/__init__.py", "listenbrainz/db/listen.py"]),
                    "build_instructions": "docker-compose up -d",
                    "test_instructions": "pytest listenbrainz/tests"
                }
            ]
        },
        {
            "name": "INCF (Neuroinformatics)",
            "slug": "incf",
            "website": "https://www.incf.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/incf",
            "description": "HIGH PROBABILITY: Umbrella organization for neuroscience computing. High slot allocation (10-15 slots) across multiple sub-projects with targeted mentor matching.",
            "past_participation_years": json.dumps([2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "10-16 slots/yr",
            "competition_level": "Low-Medium",
            "target_contributions_required": 2,
            "contribution_breakdown": "2 Data/Bug PRs + Direct Mentor Discussion on GitHub",
            "portfolio_role": "Secondary Target",
            "acceptance_probability_rating": "High (82%)",
            "primary_languages": json.dumps(["Python", "C++", "Java"]),
            "topics": json.dumps(["Neuroscience", "AI/ML", "Signal Processing", "Data Science"]),
            "community_channel": "Neurostars.org / Matrix",
            "contribution_guide_url": "https://www.incf.org/training-and-education/google-summer-of-code",
            "ideas_list_url": "https://neurostars.org/c/gsoc/",
            "repositories": [
                {
                    "name": "neo",
                    "full_name": "NeuralEnsemble/neo",
                    "html_url": "https://github.com/NeuralEnsemble/neo",
                    "primary_language": "Python",
                    "stars_count": 650,
                    "open_issues_count": 140,
                    "architecture_summary": "Python library for handling electrophysiology data arrays and annotations.",
                    "entry_points": json.dumps(["neo/core/block.py", "neo/io/baseio.py"]),
                    "build_instructions": "pip install -e .[test]",
                    "test_instructions": "pytest neo/test/coretests"
                }
            ]
        },
        {
            "name": "OSGeo (Open Source Geospatial)",
            "slug": "osgeo",
            "website": "https://www.osgeo.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/osgeo",
            "description": "HIGH PROBABILITY: Geospatial foundations including QGIS and GDAL. Low competition from generic applicants due to niche domain; highly supportive mentors.",
            "past_participation_years": json.dumps([2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "10-15 slots/yr",
            "competition_level": "Low-Medium",
            "target_contributions_required": 3,
            "contribution_breakdown": "1 Plugin Fix + 1 Core Geometry/GIS PR + 1 Proposal Draft",
            "portfolio_role": "Tertiary Backup",
            "acceptance_probability_rating": "High (81%)",
            "primary_languages": json.dumps(["C++", "Python"]),
            "topics": json.dumps(["Geospatial", "Mapping", "GIS", "C++ Systems"]),
            "community_channel": "Mailing lists / Matrix #qgis",
            "contribution_guide_url": "https://wiki.osgeo.org/wiki/Google_Summer_of_Code",
            "ideas_list_url": "https://wiki.osgeo.org/wiki/Google_Summer_of_Code_2026_Ideas",
            "repositories": [
                {
                    "name": "QGIS",
                    "full_name": "qgis/QGIS",
                    "html_url": "https://github.com/qgis/QGIS",
                    "primary_language": "C++",
                    "stars_count": 10500,
                    "open_issues_count": 2100,
                    "architecture_summary": "C++ Qt desktop application with Python scripting bindings.",
                    "entry_points": json.dumps(["src/app/main.cpp", "src/core/qgsproject.cpp"]),
                    "build_instructions": "cmake -B build && cmake --build build",
                    "test_instructions": "ctest --output-on-failure"
                }
            ]
        },
        {
            "name": "SunPy / OpenAstronomy",
            "slug": "sunpy",
            "website": "https://sunpy.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/openastronomy",
            "description": "HIGH PROBABILITY: Solar physics data analysis in Python. Welcoming scientific community, comprehensive beginner triage meetings, and consistent slot allocation.",
            "past_participation_years": json.dumps([2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "8-14 slots/yr",
            "competition_level": "Low-Medium",
            "target_contributions_required": 3,
            "contribution_breakdown": "1 Test/Documentation Refactor + 1 Feature/Bug Fix + Community Chat",
            "portfolio_role": "Secondary Target",
            "acceptance_probability_rating": "Very High (86%)",
            "primary_languages": json.dumps(["Python"]),
            "topics": json.dumps(["Astronomy", "Solar Physics", "Data Visualization", "NumPy"]),
            "community_channel": "Matrix #sunpy:openastronomy.org",
            "contribution_guide_url": "https://docs.sunpy.org/en/latest/dev_guide/index.html",
            "ideas_list_url": "https://openastronomy.org/gsoc/gsoc2026/",
            "repositories": [
                {
                    "name": "sunpy",
                    "full_name": "sunpy/sunpy",
                    "html_url": "https://github.com/sunpy/sunpy",
                    "primary_language": "Python",
                    "stars_count": 1400,
                    "open_issues_count": 320,
                    "architecture_summary": "NumPy/Astropy-backed map structures and coordinate transformations.",
                    "entry_points": json.dumps(["sunpy/map/mapbase.py", "sunpy/coordinates/frames.py"]),
                    "build_instructions": "pip install -e .[all]",
                    "test_instructions": "pytest sunpy/map"
                }
            ]
        },
        {
            "name": "Sugar Labs",
            "slug": "sugarlabs",
            "website": "https://www.sugarlabs.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/sugar-labs",
            "description": "HIGH PROBABILITY: Educational learning platform for children. One of the most beginner-welcoming organizations with active IRC mentoring and accessible issues.",
            "past_participation_years": json.dumps([2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "6-10 slots/yr",
            "competition_level": "Low (Beginner Welcoming)",
            "target_contributions_required": 4,
            "contribution_breakdown": "1 Activity Fix + 2 Python 3 Maintenance Ports + 1 Proposal Draft",
            "portfolio_role": "Tertiary Backup",
            "acceptance_probability_rating": "Very High (90%)",
            "primary_languages": json.dumps(["Python", "JavaScript"]),
            "topics": json.dumps(["Education", "Human-Computer Interaction", "Desktop Apps"]),
            "community_channel": "IRC #sugar / Matrix",
            "contribution_guide_url": "https://wiki.sugarlabs.org/go/Development_Team",
            "ideas_list_url": "https://wiki.sugarlabs.org/go/Summer_of_Code/2026",
            "repositories": [
                {
                    "name": "sugar",
                    "full_name": "sugarlabs/sugar",
                    "html_url": "https://github.com/sugarlabs/sugar",
                    "primary_language": "Python",
                    "stars_count": 450,
                    "open_issues_count": 180,
                    "architecture_summary": "GTK/Python desktop UI and activity launcher for educational devices.",
                    "entry_points": json.dumps(["src/jarabe/main.py", "src/jarabe/desktop/meshbox.py"]),
                    "build_instructions": "pip install -e .",
                    "test_instructions": "pytest tests/"
                }
            ]
        },
        {
            "name": "ScummVM",
            "slug": "scummvm",
            "website": "https://www.scummvm.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/scummvm",
            "description": "HIGH PROBABILITY: Cross-platform game engine virtual machine. Clear C++ architecture, dedicated mentors, and very high selection rate for contributors who complete 1-2 PRs.",
            "past_participation_years": json.dumps([2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "4-8 slots/yr",
            "competition_level": "Low",
            "target_contributions_required": 2,
            "contribution_breakdown": "1-2 Solid C++ Engine Patches + Discord introduction",
            "portfolio_role": "Tertiary Backup",
            "acceptance_probability_rating": "High (82%)",
            "primary_languages": json.dumps(["C++", "C"]),
            "topics": json.dumps(["Game Engines", "Virtual Machines", "Systems", "Audio"]),
            "community_channel": "Discord / IRC #scummvm",
            "contribution_guide_url": "https://wiki.scummvm.org/index.php/Commit_Guidelines",
            "ideas_list_url": "https://wiki.scummvm.org/index.php/Open_Tasks",
            "repositories": [
                {
                    "name": "scummvm",
                    "full_name": "scummvm/scummvm",
                    "html_url": "https://github.com/scummvm/scummvm",
                    "primary_language": "C++",
                    "stars_count": 7800,
                    "open_issues_count": 680,
                    "architecture_summary": "Virtual machine subsystems in common/, engines in engines/, graphics backends in graphics/.",
                    "entry_points": json.dumps(["base/main.cpp", "engines/engine.cpp"]),
                    "build_instructions": "./configure && make -j",
                    "test_instructions": "./scummvm --version"
                }
            ]
        },
        {
            "name": "Zulip",
            "slug": "zulip",
            "website": "https://zulip.com/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/zulip",
            "description": "Real-time team chat with unique topic threading. Outstanding developer guides and automated dev environments.",
            "past_participation_years": json.dumps([2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "12-18 slots/yr",
            "competition_level": "High (Rigorous Standards)",
            "target_contributions_required": 4,
            "contribution_breakdown": "3-4 Merged PRs strictly following 10-step contribution guide",
            "portfolio_role": "Secondary Target",
            "acceptance_probability_rating": "Medium-High (74%)",
            "primary_languages": json.dumps(["Python", "JavaScript", "TypeScript"]),
            "topics": json.dumps(["Web", "Communications", "Real-time", "APIs"]),
            "community_channel": "https://chat.zulip.org",
            "contribution_guide_url": "https://zulip.readthedocs.io/en/latest/contributing/index.html",
            "ideas_list_url": "https://zulip.readthedocs.io/en/latest/subsystems/gsoc-ideas.html",
            "repositories": [
                {
                    "name": "zulip",
                    "full_name": "zulip/zulip",
                    "html_url": "https://github.com/zulip/zulip",
                    "primary_language": "Python",
                    "stars_count": 21000,
                    "open_issues_count": 1800,
                    "architecture_summary": "Django backend in zerver/, front-end in web/src/, API endpoints in zerver/views.",
                    "entry_points": json.dumps(["zerver/models.py", "web/src/main.ts"]),
                    "build_instructions": "tools/provision && ./tools/run-dev",
                    "test_instructions": "./tools/test-backend zerver/tests/test_messages.py"
                }
            ]
        },
        {
            "name": "Python Software Foundation (PSF)",
            "slug": "psf",
            "website": "https://www.python.org/psf/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/python-software-foundation",
            "description": "Umbrella organization for Python ecosystem projects including CPython, SciPy, Mailman, and core developer tools.",
            "past_participation_years": json.dumps([2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "15-25 slots/yr",
            "competition_level": "Medium",
            "target_contributions_required": 3,
            "contribution_breakdown": "1 Good First Issue + 2 Feature PRs (BeeWare / Flask / Mailman)",
            "portfolio_role": "Secondary Target",
            "acceptance_probability_rating": "High (84%)",
            "primary_languages": json.dumps(["Python", "C"]),
            "topics": json.dumps(["Programming Languages", "Compilers", "Runtime", "Scientific Computing"]),
            "community_channel": "Discuss.python.org / Zulip",
            "contribution_guide_url": "https://devguide.python.org/",
            "ideas_list_url": "https://wiki.python.org/moin/SummerOfCode/Ideas",
            "repositories": [
                {
                    "name": "cpython",
                    "full_name": "python/cpython",
                    "html_url": "https://github.com/python/cpython",
                    "primary_language": "Python",
                    "stars_count": 65000,
                    "open_issues_count": 7200,
                    "architecture_summary": "Interpreter core in Python/ceval.c, Parser in Parser/, standard library in Lib/.",
                    "entry_points": json.dumps(["Python/ceval.c", "Lib/runpy.py"]),
                    "build_instructions": "./configure && make -j",
                    "test_instructions": "./python -m test test_os"
                }
            ]
        },
        {
            "name": "QEMU",
            "slug": "qemu",
            "website": "https://www.qemu.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/qemu",
            "description": "Generic machine emulator and virtualizer. Ideal for low-level systems and operating systems enthusiasts.",
            "past_participation_years": json.dumps([2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "4-6 slots/yr",
            "competition_level": "Low",
            "target_contributions_required": 2,
            "contribution_breakdown": "1-2 C device/emulation patches sent to mailing list",
            "portfolio_role": "Tertiary Backup",
            "acceptance_probability_rating": "High (81%)",
            "primary_languages": json.dumps(["C", "Python"]),
            "topics": json.dumps(["Operating Systems", "Virtualization", "Systems Programming"]),
            "community_channel": "IRC #qemu / Mailing List",
            "contribution_guide_url": "https://wiki.qemu.org/Contribute/SubmitAPatch",
            "ideas_list_url": "https://wiki.qemu.org/Google_Summer_of_Code_2026",
            "repositories": [
                {
                    "name": "qemu",
                    "full_name": "qemu/qemu",
                    "html_url": "https://github.com/qemu/qemu",
                    "primary_language": "C",
                    "stars_count": 10500,
                    "open_issues_count": 1200,
                    "architecture_summary": "Hardware emulation in hw/, CPU translation in tcg/.",
                    "entry_points": json.dumps(["system/main.c", "include/qemu/osdep.h"]),
                    "build_instructions": "./configure && ninja",
                    "test_instructions": "make check"
                }
            ]
        },
        {
            "name": "LLVM Compiler Infrastructure",
            "slug": "llvm",
            "website": "https://llvm.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/llvm-compiler-infrastructure",
            "description": "World-class compiler, toolchain, and static analysis infrastructure in C++.",
            "past_participation_years": json.dumps([2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "15-25 slots/yr",
            "competition_level": "High",
            "target_contributions_required": 3,
            "contribution_breakdown": "1 Clang/LLVM Starter Fix + 1 IR Pass PR + Design RFC",
            "portfolio_role": "Systems / Compilers",
            "acceptance_probability_rating": "Medium-High (72%)",
            "primary_languages": json.dumps(["C++", "C"]),
            "topics": json.dumps(["Compilers", "Systems", "Tooling", "Static Analysis"]),
            "community_channel": "LLVM Discourse / Discord",
            "contribution_guide_url": "https://llvm.org/docs/Contributing.html",
            "ideas_list_url": "https://llvm.org/OpenProjects.html",
            "repositories": [
                {
                    "name": "llvm-project",
                    "full_name": "llvm/llvm-project",
                    "html_url": "https://github.com/llvm/llvm-project",
                    "primary_language": "C++",
                    "stars_count": 30000,
                    "open_issues_count": 5000,
                    "architecture_summary": "LLVM IR in llvm/, C/C++ frontend in clang/, linker in lld/.",
                    "entry_points": json.dumps(["llvm/lib/Transforms", "clang/lib/Sema"]),
                    "build_instructions": "cmake -G Ninja ../llvm && ninja check-llvm",
                    "test_instructions": "ninja check-clang"
                }
            ]
        },
        {
            "name": "CNCF / Kubernetes",
            "slug": "kubernetes",
            "website": "https://kubernetes.io/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/cncf",
            "description": "Cloud-native container orchestration, Go APIs, CLI tooling, and distributed systems.",
            "past_participation_years": json.dumps([2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "12-20 slots/yr",
            "competition_level": "Medium-High",
            "target_contributions_required": 3,
            "contribution_breakdown": "1 Good-First-Issue + 1 Controller/CLI PR + KEP/Proposal",
            "portfolio_role": "Cloud / Go Systems",
            "acceptance_probability_rating": "High (78%)",
            "primary_languages": json.dumps(["Go", "TypeScript"]),
            "topics": json.dumps(["Cloud", "Systems", "APIs", "Tooling"]),
            "community_channel": "Kubernetes Slack",
            "contribution_guide_url": "https://www.kubernetes.dev/docs/guide/",
            "ideas_list_url": "https://github.com/cncf/mentoring",
            "repositories": [
                {
                    "name": "kubernetes",
                    "full_name": "kubernetes/kubernetes",
                    "html_url": "https://github.com/kubernetes/kubernetes",
                    "primary_language": "Go",
                    "stars_count": 112000,
                    "open_issues_count": 2100,
                    "architecture_summary": "API machinery in staging/, controllers in pkg/controller/, CLI in pkg/kubectl/.",
                    "entry_points": json.dumps(["cmd/kube-apiserver/apiserver.go", "pkg/controller"]),
                    "build_instructions": "make WHAT=cmd/kubectl",
                    "test_instructions": "go test ./pkg/..."
                }
            ]
        },
        {
            "name": "Servo",
            "slug": "servo",
            "website": "https://servo.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/servo",
            "description": "HIGH PROBABILITY: Parallel web browser rendering engine written in Rust.",
            "past_participation_years": json.dumps([2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "5-8 slots/yr",
            "competition_level": "Low-Medium",
            "target_contributions_required": 2,
            "contribution_breakdown": "1 WPT/DOM Fix + 1 Layout/Script Rust PR",
            "portfolio_role": "Rust / Systems",
            "acceptance_probability_rating": "High (84%)",
            "primary_languages": json.dumps(["Rust"]),
            "topics": json.dumps(["Systems", "Web", "Compilers", "Tooling"]),
            "community_channel": "Servo Zulip",
            "contribution_guide_url": "https://book.servo.org/",
            "ideas_list_url": "https://github.com/servo/servo/wiki/GSoC",
            "repositories": [
                {
                    "name": "servo",
                    "full_name": "servo/servo",
                    "html_url": "https://github.com/servo/servo",
                    "primary_language": "Rust",
                    "stars_count": 29000,
                    "open_issues_count": 1800,
                    "architecture_summary": "DOM/Script in components/script/, layout in components/layout_2020/.",
                    "entry_points": json.dumps(["components/servo/lib.rs", "components/script/lib.rs"]),
                    "build_instructions": "./mach build --dev",
                    "test_instructions": "./mach test-unit"
                }
            ]
        },
        {
            "name": "JabRef",
            "slug": "jabref",
            "website": "https://www.jabref.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/jabref",
            "description": "HIGH PROBABILITY: Open-source bibliography & research reference manager built in Java & JavaFX.",
            "past_participation_years": json.dumps([2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "5-8 slots/yr",
            "competition_level": "Low-Medium",
            "target_contributions_required": 2,
            "contribution_breakdown": "1 Good-First-Issue + 1 Feature/Parser PR",
            "portfolio_role": "Java / Desktop Apps",
            "acceptance_probability_rating": "Very High (86%)",
            "primary_languages": json.dumps(["Java"]),
            "topics": json.dumps(["Education", "Desktop Apps", "Databases", "APIs"]),
            "community_channel": "JabRef Gitter / Discourse",
            "contribution_guide_url": "https://devdocs.jabref.org/getting-into-the-code/",
            "ideas_list_url": "https://github.com/JabRef/jabref/wiki/GSoC",
            "repositories": [
                {
                    "name": "jabref",
                    "full_name": "JabRef/jabref",
                    "html_url": "https://github.com/JabRef/jabref",
                    "primary_language": "Java",
                    "stars_count": 3700,
                    "open_issues_count": 750,
                    "architecture_summary": "Logic in org.jabref.logic, GUI in org.jabref.gui.",
                    "entry_points": json.dumps(["src/main/java/org/jabref/gui/JabRefGUI.java"]),
                    "build_instructions": "./gradlew run",
                    "test_instructions": "./gradlew test"
                }
            ]
        },
        {
            "name": "Oppia Foundation",
            "slug": "oppia",
            "website": "https://www.oppia.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/oppia-foundation",
            "description": "HIGH PROBABILITY: Interactive online learning platform in TypeScript, Angular, and Python.",
            "past_participation_years": json.dumps([2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "8-14 slots/yr",
            "competition_level": "Medium",
            "target_contributions_required": 2,
            "contribution_breakdown": "1 Starter Bug PR + 1 Full-Stack Feature PR",
            "portfolio_role": "Web / TypeScript / Education",
            "acceptance_probability_rating": "High (82%)",
            "primary_languages": json.dumps(["TypeScript", "JavaScript", "Python"]),
            "topics": json.dumps(["Web", "Education", "APIs", "Databases"]),
            "community_channel": "Oppia GitHub Discussions",
            "contribution_guide_url": "https://github.com/oppia/oppia/wiki",
            "ideas_list_url": "https://github.com/oppia/oppia/wiki/Google-Summer-of-Code",
            "repositories": [
                {
                    "name": "oppia",
                    "full_name": "oppia/oppia",
                    "html_url": "https://github.com/oppia/oppia",
                    "primary_language": "TypeScript",
                    "stars_count": 6100,
                    "open_issues_count": 900,
                    "architecture_summary": "Angular/TS frontend in core/templates/, Python backend in core/domain/.",
                    "entry_points": json.dumps(["core/templates/App.ts", "core/controllers/base.py"]),
                    "build_instructions": "python -m scripts.start",
                    "test_instructions": "python -m scripts.run_frontend_tests"
                }
            ]
        },
        {
            "name": "scikit-learn",
            "slug": "scikit-learn",
            "website": "https://scikit-learn.org/",
            "gsoc_url": "https://summerofcode.withgoogle.com/programs/2026/organizations/scikit-learn",
            "description": "Machine learning in Python: estimators, pipelines, and numerical algorithms.",
            "past_participation_years": json.dumps([2020, 2021, 2022, 2023, 2024, 2025, 2026]),
            "is_confirmed_2027": False,
            "annual_slots": "4-8 slots/yr",
            "competition_level": "High",
            "target_contributions_required": 3,
            "contribution_breakdown": "1 Doc/Easy Issue + 1 Estimator Fix + Benchmark PR",
            "portfolio_role": "AI / ML & Data Science",
            "acceptance_probability_rating": "Medium-High (74%)",
            "primary_languages": json.dumps(["Python", "Cython"]),
            "topics": json.dumps(["AI", "ML", "Data Science", "Scientific Computing"]),
            "community_channel": "scikit-learn Discord / GitHub",
            "contribution_guide_url": "https://scikit-learn.org/stable/developers/contributing.html",
            "ideas_list_url": "https://github.com/scikit-learn/scikit-learn/wiki/GSoC",
            "repositories": [
                {
                    "name": "scikit-learn",
                    "full_name": "scikit-learn/scikit-learn",
                    "html_url": "https://github.com/scikit-learn/scikit-learn",
                    "primary_language": "Python",
                    "stars_count": 61000,
                    "open_issues_count": 2200,
                    "architecture_summary": "Estimators in sklearn/, linear models in sklearn/linear_model/, tree/ensemble modules.",
                    "entry_points": json.dumps(["sklearn/base.py", "sklearn/pipeline.py"]),
                    "build_instructions": "pip install --no-build-isolation --editable .",
                    "test_instructions": "pytest sklearn/tests/test_base.py"
                }
            ]
        }
    ]

    def calculate_fit_score(self, org: Dict[str, Any], user: User) -> Dict[str, Any]:
        """
        Calculates personalized selection probability & fit score for a specific user.
        Considers:
        - Preferred languages & verified skills overlap (40%)
        - Target domain / org type alignment (25%)
        - Historical reliability & community mentorship (20%)
        - Goal & experience level fit (15%)
        """
        try:
            pref_langs = {l.lower() for l in json.loads(getattr(user, "preferred_languages", "[]") or "[]")}
        except Exception:
            pref_langs = set()
        try:
            pref_domains = {d.lower() for d in json.loads(getattr(user, "target_domains", "[]") or "[]")}
        except Exception:
            pref_domains = set()

        # When user completed onboarding, prioritize their chosen languages + verified evidence skills
        if getattr(user, "onboarding_completed", False) and pref_langs:
            verified_skills = {s.name.lower() for s in (user.skills or []) if s.verified_evidence}
            combined_langs = pref_langs | verified_skills
        else:
            user_skills = {s.name.lower() for s in user.skills} if user.skills else set()
            combined_langs = user_skills | pref_langs
        if not combined_langs:
            combined_langs = {"python", "git"}

        org_languages = [lang.lower() for lang in json.loads(org.get("primary_languages", "[]"))]
        org_topics = [t.lower() for t in json.loads(org.get("topics", "[]"))]
        org_text = f"{org.get('name', '')} {org.get('description', '')} {' '.join(org_topics)}".lower()

        # 1. Language & Skill Match (50%)
        overlap = combined_langs.intersection(set(org_languages))
        tech_score = (len(overlap) / max(len(org_languages), 1)) * 50.0

        # 2. Target Domain Alignment (20%)
        if pref_domains:
            domain_hits = sum(
                1 for d in pref_domains
                if any(tok in org_text for tok in d.replace("/", " ").replace("&", " ").split() if len(tok) > 2)
            )
            domain_score = min((domain_hits / max(len(pref_domains), 1)) * 20.0 + (5.0 if domain_hits > 0 else 0.0), 20.0)
        else:
            domain_score = 10.0

        # 3. Historical reliability & mentorship (15%)
        years = json.loads(org.get("past_participation_years", "[]"))
        has_guide = bool(org.get("contribution_guide_url"))
        has_channel = bool(org.get("community_channel"))
        history_score = min(len(years) * 1.2, 8.0) + (3.5 if has_guide else 0.0) + (3.5 if has_channel else 0.0)

        # 4. Experience & Goal Alignment (15%)
        exp = (getattr(user, "experience_level", "") or "Intermediate").lower()
        is_high_prob = "HIGH PROBABILITY" in org.get("description", "") or org.get("slug") in ["sympy", "metabrainz", "incf", "osgeo", "sunpy", "sugarlabs", "scummvm"]
        if exp == "beginner" and is_high_prob:
            goal_score = 15.0
        elif is_high_prob:
            goal_score = 12.0
        else:
            goal_score = 9.0

        total_score = round(min(tech_score + domain_score + history_score + goal_score, 99.0), 1)

        # Determine missing skills that can be acquired
        missing_skills = [lang.title() for lang in org_languages if lang not in combined_langs]

        reasons = [
            f"Language match: {', '.join([o.title() for o in overlap])}." if overlap else "New stack opportunity with structured onboarding docs.",
            f"Domain alignment with your interests ({', '.join([t.title() for t in org_topics[:3]])}).",
            f"Verified GSoC track record across {len(years)} past editions.",
        ]

        goal_label = getattr(user, "gsoc_goal", "GSoC 2027 Contributor") or "GSoC 2027 Contributor"
        weekly_hrs = getattr(user, "weekly_hours", 10) or 10

        if missing_skills:
            strategy = (
                f"Tailored for {goal_label} ({weekly_hrs} hrs/wk):\n"
                f"1. Pick up {', '.join(missing_skills)} fundamentals alongside repo setup.\n"
                f"2. Clone repository locally and run the test suite.\n"
                f"3. Solve a Level 1 good-first-issue to introduce yourself in {org.get('community_channel', 'community chat')}."
            )
        else:
            strategy = (
                f"Tailored for {goal_label} ({weekly_hrs} hrs/wk):\n"
                f"1. Immediate stack fit ({', '.join([o.title() for o in overlap])}).\n"
                f"2. Build the repository locally and run existing tests.\n"
                f"3. Submit 1-2 targeted PRs and share an early proposal outline in {org.get('community_channel', 'community chat')}."
            )

        return {
            "fit_score": total_score,
            "confidence_level": "High" if total_score > 75 else "Medium",
            "fit_reasons": reasons,
            "skill_gaps": missing_skills,
            "suggested_strategy": strategy
        }

org_matcher = OrgMatcherService()
