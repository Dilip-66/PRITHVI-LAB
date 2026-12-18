# File Tree: prithvi-lab

**Generated:** 11/17/2026, 5:28:01 AM
**Root Path:** `/Users/macbook/Desktop/projects/prithvi-lab`

```
├── 📁 3d-engine
│   ├── 📁 public
│   │   ├── 📁 models
│   │   └── 📁 textures
│   └── 📁 src
├── 📁 backend
│   ├── 📁 app
│   │   ├── 📁 ai
│   │   ├── 📁 api
│   │   │   ├── 📁 v1
│   │   │   │   ├── 🐍 __init__.py
│   │   │   │   ├── 🐍 health.py
│   │   │   │   └── 🐍 router.py
│   │   │   ├── 🐍 __init__.py
│   │   │   └── 🐍 dependencies.py
│   │   ├── 📁 config
│   │   │   └── 🐍 __init__.py
│   │   ├── 📁 core
│   │   │   ├── 🐍 __init__.py
│   │   │   ├── 🐍 config.py
│   │   │   ├── 🐍 database.py
│   │   │   ├── 🐍 domain_errors.py
│   │   │   └── 🐍 unit_of_work.py
│   │   ├── 📁 models
│   │   │   ├── 🐍 __init__.py
│   │   │   ├── 🐍 classroom.py
│   │   │   ├── 🐍 experiment.py
│   │   │   ├── 🐍 identity.py
│   │   │   └── 🐍 review.py
│   │   ├── 📁 persistence
│   │   │   ├── 🐍 __init__.py
│   │   │   ├── 🐍 experiment_serializers.py
│   │   │   └── 🐍 serializers.py
│   │   ├── 📁 repositories
│   │   │   ├── 🐍 __init__.py
│   │   │   ├── 🐍 contracts.py
│   │   │   ├── 🐍 postgres.py
│   │   │   ├── 🐍 postgres_experiment.py
│   │   │   ├── 🐍 postgres_experiment_revision.py
│   │   │   ├── 🐍 postgres_group.py
│   │   │   ├── 🐍 postgres_idempotency.py
│   │   │   ├── 🐍 postgres_review_grant.py
│   │   │   ├── 🐍 postgres_session.py
│   │   │   └── 🐍 postgres_teacher_review.py
│   │   ├── 📁 schemas
│   │   │   ├── 🐍 __init__.py
│   │   │   └── 🐍 experiment.py
│   │   ├── 📁 scientific_engine
│   │   │   ├── 📁 pendulum
│   │   │   │   ├── 🐍 __init__.py
│   │   │   │   ├── 🐍 calculations.py
│   │   │   │   ├── 🐍 comparison.py
│   │   │   │   └── 🐍 experimental.py
│   │   │   └── 🐍 __init__.py
│   │   ├── 📁 security
│   │   │   ├── 🐍 __init__.py
│   │   │   └── 🐍 join_codes.py
│   │   ├── 📁 services
│   │   │   ├── 🐍 __init__.py
│   │   │   ├── 🐍 authorization.py
│   │   │   ├── 🐍 experiment_application.py
│   │   │   ├── 🐍 experiment_lifecycle.py
│   │   │   ├── 🐍 idempotency.py
│   │   │   └── 🐍 revision.py
│   │   ├── 🐍 __init__.py
│   │   └── 🐍 main.py
│   ├── 📁 tests
│   │   ├── 📁 integration
│   │   ├── 📁 scientific
│   │   │   ├── 🐍 test_pendulum.py
│   │   │   ├── 🐍 test_pendulum_comparison.py
│   │   │   └── 🐍 test_pendulum_experimental.py
│   │   └── 📁 unit
│   │       ├── 🐍 test_api_dependencies.py
│   │       ├── 🐍 test_authorization.py
│   │       ├── 🐍 test_classroom.py
│   │       ├── 🐍 test_config.py
│   │       ├── 🐍 test_domain_errors.py
│   │       ├── 🐍 test_experiment_lifecycle.py
│   │       ├── 🐍 test_experiment_models.py
│   │       ├── 🐍 test_experiment_persistence_serializers.py
│   │       ├── 🐍 test_experiment_schemas.py
│   │       ├── 🐍 test_health.py
│   │       ├── 🐍 test_idempotency.py
│   │       ├── 🐍 test_identity.py
│   │       ├── 🐍 test_join_codes.py
│   │       ├── 🐍 test_persistence_serializers.py
│   │       ├── 🐍 test_postgres_actor_repository.py
│   │       ├── 🐍 test_postgres_experiment_repository.py
│   │       ├── 🐍 test_postgres_experiment_revision.py
│   │       ├── 🐍 test_postgres_group_repository.py
│   │       ├── 🐍 test_postgres_idempotency.py
│   │       ├── 🐍 test_postgres_review_grant_repository.py
│   │       ├── 🐍 test_postgres_session_repository.py
│   │       ├── 🐍 test_postgres_teacher_review.py
│   │       ├── 🐍 test_repository_contracts.py
│   │       ├── 🐍 test_revision.py
│   │       ├── 🐍 test_teacher_review.py
│   │       └── 🐍 test_unit_of_work.py
│   ├── ⚙️ pytest.ini
│   └── 📄 requirements.txt
├── 📁 docs
│   ├── 📁 api
│   ├── 📁 architecture
│   ├── 📁 database
│   └── 📁 development
├── 📁 frontend
│   └── 📁 src
├── 📁 infrastructure
│   ├── 📁 docker
│   ├── 📁 scripts
│   └── 📁 supabase
│       └── 📁 migrations
├── 📁 public
│   └── 📁 models
│       └── 📁 cozy-science-lab
│           ├── 📄 ammonia-molecule.glb
│           ├── ⚙️ asset-index.json
│           ├── 📄 atom-model.glb
│           ├── 📄 atomic-orbitals.glb
│           ├── 📄 beaker.glb
│           ├── 📄 benzene-molecule.glb
│           ├── 📄 bohr-model.glb
│           ├── 📄 bunsen-burner.glb
│           ├── 📄 burette.glb
│           ├── 📄 butane-molecule.glb
│           ├── 📄 caffeine-molecule.glb
│           ├── 📄 carbon-atom.glb
│           ├── 📄 cell-membrane.glb
│           ├── 📄 co2-molecule.glb
│           ├── 📄 cyclohexane.glb
│           ├── 📄 earth-layers.glb
│           ├── 📄 erlenmeyer-flask.glb
│           ├── 📄 glass-prism.glb
│           ├── 📄 glucose-molecule.glb
│           ├── 📄 gold-atom.glb
│           ├── 📄 graduated-cylinder.glb
│           ├── 📄 gravity-well.glb
│           ├── 📄 greenhouse-effect.glb
│           ├── 📄 horseshoe-magnet.glb
│           ├── 📄 lab-bench.glb
│           ├── 📄 lab-funnel.glb
│           ├── 📄 lithium-atom.glb
│           ├── 📄 lunar-eclipse.glb
│           ├── 📄 methane-molecule.glb
│           ├── 📄 molecular-geometry-set.glb
│           ├── 📄 molecule-kit.glb
│           ├── 📄 molecule-model.glb
│           ├── 📄 newtons-cradle.glb
│           ├── 📄 nitrogen-atom.glb
│           ├── 📄 oxygen-atom.glb
│           ├── 📄 pendulum.glb
│           ├── 📄 petri-dish.glb
│           ├── 📄 pipette.glb
│           ├── 📄 prokaryotic-cell.glb
│           ├── 📄 protein-model.glb
│           ├── 📄 quantum-computer.glb
│           ├── 📄 retort-stand.glb
│           ├── 📄 round-bottom-flask.glb
│           ├── 📄 safety-goggles.glb
│           ├── 📄 solar-eclipse.glb
│           ├── 📄 tesla-coil.glb
│           ├── 📄 uranium-atom.glb
│           ├── 📄 van-de-graaff-generator.glb
│           ├── 📄 water-cycle.glb
│           ├── 📄 water-molecule.glb
│           ├── 📄 x-ray-tube.glb
│           └── 📄 xef4-molecule.glb
├── 📁 scripts
│   └── 📄 download-lab-assets.mjs
├── 📁 shared
│   ├── 📁 constants
│   ├── 📁 contracts
│   ├── 📁 types
│   └── 📁 validation
├── 📁 supabase
│   ├── 📁 .temp
│   │   └── 📄 cli-latest
│   ├── 📁 migrations
│   │   └── 📄 202611160001_initial_schema.sql
│   ├── ⚙️ .gitignore
│   └── ⚙️ config.toml
├── ⚙️ .gitignore
└── 📝 README.md
```

---
*Generated by FileTree Pro Extension*