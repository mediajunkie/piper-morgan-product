# Remote branch sweep, 2026-12-03 (CIO)

Asked by xian via Exec (01M8Y99M0B): a one-time cleanup of remote branches, by Lead's method. Nothing here is deleted until xian says yes. Restore any branch with `git push origin <sha>:refs/heads/<name>`.

**Measured:** `git fetch origin --prune`, then `git cherry origin/main <branch>` for each of the 251 remote branches outside `main` and `lead/`. `lead/` now holds only the held `lead/2424-list-project-arg-r1123`, so it is out of scope. Content check, not ancestry: landings here are rebased. Every tip below matched the remote again just before this file was written.

| Group | Count | Proposed |
|---|---|---|
| A. All commits on main | 218 | delete (`branch-sweep-delete-A.txt`, one name per line) |
| B. Snapshot names (backup, stable, preserve, old) | 6 | xian decides by name; kept on purpose once |
| C. xian's own branches | 2 | xian's |
| D. Lead's, no commits on main | 16 | Lead reads them as with the 27 |
| E. Others with commits not on main | 9 | listed; owners named in the proposal |

`gh-pages` (group E) is not what Pages serves: Pages serves from `main` at `/docs` (`gh api repos/.../pages`).

## A. All commits on main (218)

| Branch | Tip SHA | Last commit | Commits not on main |
|---|---|---|---|
| `ci/activation-clean` | `d0f32d19fadbdf0c9c88dd6862b13f51aabd4e45` | 2025-10-12 | +0/0 |
| `cio/2388-exceptions` | `12c42ff864fd897a9f82a3bc588fad15ce70c80d` | 2026-11-16 | +0/0 |
| `cio/2388-seat-session` | `ff8b9d51b732b4622667510ea21b22ad8e84f22d` | 2026-11-16 | +0/0 |
| `cio/9u-remembered-pass` | `834eae995df05917a177154615ba8224d01d7b6e` | 2026-11-16 | +0/0 |
| `claude-md-proposed` | `c18d3849b7459a9496967e6d9bfed54ffaac0b4f` | 2025-11-24 | +0/0 |
| `claude/1010-kg-privacy-placeholders-remove` | `522a9a6225efc46f722dca4314693fe4b7552200` | 2026-05-14 | +0/0 |
| `claude/1014-exclude-paths-refactor` | `cfcb5947708a77068a370785fb823edcb3bbc8c8` | 2026-04-29 | +0/0 |
| `claude/1017-output-content-filter` | `a619cb8ab20001cbe3aef10f542ed0d3e4135de9` | 2026-05-15 | +0/0 |
| `claude/1017-phase-3-probe-set` | `68b5cf319c67d9c19675d6fda9d411d199c91b95` | 2026-05-15 | +0/0 |
| `claude/1018-phase-2-audit-durability` | `795fbca7d3b27cc04d8ba78f233996420f28a0d5` | 2026-05-02 | +0/0 |
| `claude/1019-adaptive-boundaries-remove` | `7e33c16cbffeb633cf984d0d56671eefa4e8297b` | 2026-05-14 | +0/0 |
| `claude/1021-user-history-db-backend` | `8053491b04156ec9cd3c7e92ceee05316258cd31` | 2026-05-14 | +0/0 |
| `claude/1027-opus-repoint` | `daaa69d4a1bc7718380a61f3bb266d2cf0fc3ef2` | 2026-05-04 | +0/0 |
| `claude/1039-intent-coverage-milestones-releases` | `41778456667bd93b639de144f14916efc447ee0d` | 2026-05-04 | +0/0 |
| `claude/1040-intent-coverage-labels-branches` | `a1118b7280e8bf000ebed5711e52f6c9209b62a9` | 2026-05-04 | +0/0 |
| `claude/1042-repo-default-cleanup` | `a50923f85be6edc7172b5de226eca5fbd5b61871` | 2026-05-04 | +0/0 |
| `claude/1052-standup-conv-persistence` | `a76aa3ccac592ad7840323b3a452b3c0e9ae08ce` | 2026-05-05 | +0/0 |
| `claude/1053-standup-test-migration` | `cbbfbe6ac1acbc0abd671d181949fa9ebd3a611b` | 2026-05-07 | +0/0 |
| `claude/1055-boundary-enforcer-cleanup` | `07187977d68ffeb38991c0235da14cd041635219` | 2026-05-05 | +0/0 |
| `claude/1059-notion-activation` | `8b6cfa7ffb549524c1a4e858decac14071b3951c` | 2026-05-13 | +0/0 |
| `claude/1065-setup-wizard-text` | `96d4eb290c5761eeeeb380451bcfa2b823f09e0b` | 2026-05-09 | +0/0 |
| `claude/1066-issue-number-slot-fill` | `e8fc430f9f1ea9cb5730f63dbe8b5e3debde890b` | 2026-05-09 | +0/0 |
| `claude/1067-doc-update-routing` | `e3e6df72dd34463e193cb9aae7e538539e391f33` | 2026-05-09 | +0/0 |
| `claude/1068-pre-classifier-tests` | `f26726894e2016beb0179c77087a983569ae9f14` | 2026-05-12 | +0/0 |
| `claude/1069-attention-query-template` | `d3090e8ecbf80fc0657eebf196806fe4fd995a09` | 2026-05-12 | +0/0 |
| `claude/1070-multi-turn-harness` | `d351feb522c4910aa4767842d7f7f553aa237cda` | 2026-05-13 | +0/0 |
| `claude/1071-audit-log-validation-failures` | `1bda82ec42e1396d5e5ec4bd458cb6e6f7ae41c4` | 2026-05-11 | +0/0 |
| `claude/1072-regex-pattern` | `560e318678e9cc55050254aed8ea4aed0a6e15ce` | 2026-05-09 | +0/0 |
| `claude/1073-auth-test-fixtures` | `f1f3854cf4b59e3fd3468f7fca7d52ad725a5d9b` | 2026-05-11 | +0/0 |
| `claude/1078-friendly-error-set-cookie` | `e353e6306f6804ee56c38909de3829af0c3e8546` | 2026-05-12 | +0/0 |
| `claude/1087-jwt-secret-prod-guard` | `05c4224fecbbc6b3a36309277f0004aefc7185e1` | 2026-05-15 | +0/0 |
| `claude/1088-github-adapter-demo-fallback` | `1198664b4b98fbd8eb4c40d69d1a88667b5b7f9f` | 2026-05-15 | +0/0 |
| `claude/1091-jwt-test-rot` | `b11d95749c938031101ecf7af20a5758476db9a2` | 2026-05-15 | +0/0 |
| `claude/1092-orch-engine-latent-bugs` | `6989fcab5449313baa7c8d3919213a6ddeef8959` | 2026-05-15 | +0/0 |
| `claude/1187-floor-wiring` | `c2e03fd877e7546797cfc0c9bec7c2a7a7ada3c8` | 2026-06-12 | +0/0 |
| `claude/790-trust-gated-calendar` | `1744671ffaf0f8896d74d65aec4ea49c12fad257` | 2026-05-03 | +0/0 |
| `claude/857-token-refresh` | `09a726eb3bc696214428b50d8c61a7508e79acaf` | 2026-05-11 | +0/0 |
| `claude/86-precompact-hook` | `039787ee10888aaaed2911b00d863dba12faf59d` | 2026-05-08 | +0/0 |
| `claude/869-project-config-ia` | `9101a7b92799ea05c44384e97590db0109bea480` | 2026-05-05 | +0/0 |
| `claude/900-standup-3part-structural` | `79024e9c68e48c583d9b3707abb826f4c307a9e9` | 2026-05-05 | +0/0 |
| `claude/921-fastapi-upgrade` | `9f3189a1a12a8180101bdd769ef36d7b1903df20` | 2026-05-10 | +0/0 |
| `claude/932-leak-check-honest-unknown` | `8a3eaeab22a16c252d430450f0fa7aae3ecaef5e` | 2026-05-09 | +0/0 |
| `claude/933-reenable-key-validation` | `20d82495b1884627b520efaaf31e59052bcda4e8` | 2026-05-09 | +0/0 |
| `claude/935-analytics-persistence` | `9c61021688a9a77582206e9e3dfaeb9fbc159dcb` | 2026-05-09 | +0/0 |
| `claude/936-userservice-db-persistence` | `ea36ae8fb94209ae5bbab44ce4a5e97248ca82f8` | 2026-05-09 | +0/0 |
| `claude/948-fix-orphan-tasks` | `a57752001b170a441be8808d9c38a047c8765949` | 2026-04-30 | +0/0 |
| `claude/983-context-blocked` | `6c93b4b2f0254f52ff59d26e7a0dedd06316977e` | 2026-05-12 | +0/0 |
| `claude/984-context-cache-redis-ttl` | `385de3edddbbd10d212197d75185f347e1461d42` | 2026-05-12 | +0/0 |
| `claude/985-context-sprint` | `2c08adbc841772944112cfe2403a3a6072101ac0` | 2026-05-12 | +0/0 |
| `claude/986-context-activity` | `2fe81366ab5ebaaf16754c6a83c2197feb28aeaf` | 2026-05-12 | +0/0 |
| `claude/992-ethics-activate` | `fc75b1b048da60c57b19a493918146b9b55f88b9` | 2026-04-27 | +0/0 |
| `claude/adoring-jackson-c2bc12` | `8ccb127b8578ba7a17238b44e6183f02b9996d53` | 2026-05-10 | +0/0 |
| `claude/arch-cycle` | `e7dcaf985253670ec0b35f485535ed616da75d3b` | 2026-10-12 | +0/0 |
| `claude/cio-cycle` | `38b2fd80bc11c5a4364d54f67364bbeb511bea32` | 2026-10-12 | +0/0 |
| `claude/cio-fleet-deny-fly` | `7acc556e63c0dea31d4bc0beede892623be9206f` | 2026-11-27 | +0/0 |
| `claude/cio-fleet-deny-piper-shared` | `ed85825f3cc5bc722d1dcd30233aaf28a4dd6681` | 2026-11-22 | +0/0 |
| `claude/cio-promote-hold` | `0bfeebc8de3033a34de5a4af3db5c205341abb3d` | 2026-11-20 | +0/0 |
| `claude/cio-seat-comment` | `68e1534bb4d5817ad08ae656e89efbb62123fd2d` | 2026-11-20 | +0/0 |
| `claude/cio-seat-disconnect` | `b73fdb98aeebbb6a10f90ee21ec24208236cc505` | 2026-11-20 | +0/0 |
| `claude/cio-site-internal-guard` | `6e22d5b3df07975f7fc7dab3a08f50d37883b224` | 2026-11-22 | +0/0 |
| `claude/cio-steps-pin-literals` | `f3e9db38cdeed025f37000d5579cbbac78034207` | 2026-11-24 | +0/0 |
| `claude/cleanup-batch-2026-04-28` | `22b893952306f633b1fdd6179932c96b7e8f30ff` | 2026-04-29 | +0/0 |
| `claude/comms-cycle` | `f7501fb3af4035911c3a74e3f7515f8d00fa8b59` | 2026-10-12 | +0/0 |
| `claude/comms-draft-blog-post-skill` | `17a9847cdd8a17a61a7adb779a7c5c2744d7ad48` | 2026-05-15 | +0/0 |
| `claude/comms-editorial-may-17` | `0aa6acf654856cdda94097024b46149ecfd102b1` | 2026-05-18 | +0/0 |
| `claude/comms-family-resemblance-prep` | `ac66aff49052666d9f2b255acb9b7e1fc97acb08` | 2026-05-16 | +0/0 |
| `claude/comms-may-18` | `2bc7c69f81a763d9298da592a9ae8cee7b79dd61` | 2026-05-19 | +0/0 |
| `claude/comms-narratives-may-19` | `3ca3bb10ed9e2f0d0b16a713c210b97b72c4403f` | 2026-05-20 | +0/0 |
| `claude/comms-narratives-may-20` | `d51e9342a4c69380096b102f3c2fd24cefb0e87f` | 2026-05-20 | +0/0 |
| `claude/comms-narratives-may-21` | `059e39295e7100d0579b3a0a7d66fa4a7f0f5dd6` | 2026-05-23 | +0/0 |
| `claude/cxo-cycle` | `2344f8649bb9356484eb785194e712173df6786d` | 2026-10-11 | +0/0 |
| `claude/cxo-mux-step-3-cluster-review-2026-05-24` | `d187fba9adf2d9512ab1a776329878b22b08e5e8` | 2026-05-24 | +0/0 |
| `claude/cxo-mux-surface-2-2026-05-19` | `f44200f30a30bceb2e06017c04c20d3e76bbe9d6` | 2026-05-19 | +0/0 |
| `claude/cxo-mux-surface-4-2026-05-20` | `8d4d104394dbbd33ce5586a8e2485ee28958ae51` | 2026-05-20 | +0/0 |
| `claude/cxo-mux-surface-7-2026-05-18` | `eebae56c4d4d2941ebc0874f0f9bc333a4486b45` | 2026-05-18 | +0/0 |
| `claude/cxo-pdr005-experience-section-2026-05-18` | `f2510ac648d4469d024a495bf392a2d9ecdae7f7` | 2026-05-18 | +0/0 |
| `claude/distracted-sammet` | `a4798667238466ebc1b31bed78e79de5d6edc420` | 2026-03-14 | +0/0 |
| `claude/docs-cycle` | `044a3acb49dbebfd47531dd11c28d7427098389a` | 2026-10-11 | +0/0 |
| `claude/docs-duty-cycle-2026-05-18` | `2d89575d3a3beebad17a4a74318a289b37fa7532` | 2026-05-19 | +0/0 |
| `claude/docs-may-16-omnibus` | `6d43c3dc5cc211569a7402328213711a47591995` | 2026-05-16 | +0/0 |
| `claude/docs-may-17-omnibus` | `2f81a81c65150b430f86c90f3b03b377aff9f250` | 2026-05-17 | +0/0 |
| `claude/docs-may-18-omnibus` | `9bd658fd6bb0e5ad0fab22308276cd373aeca8bd` | 2026-05-18 | +0/0 |
| `claude/evaluate-context-hub-7CBKi` | `74fd39ba2c7506a85b28aa32475d4221b89416ff` | 2026-03-12 | +0/0 |
| `claude/exec-cycle` | `6289f37abcecd6ea277c7513c84ef6ad469766d3` | 2026-10-12 | +0/0 |
| `claude/host-cycle` | `f7a65230348d5c94e7397554d5bc0a8254cc7903` | 2026-10-12 | +0/0 |
| `claude/insight-pull-push-impl` | `9996a47da30f19de293bd587ea06b52b9e1c807a` | 2026-06-01 | +0/0 |
| `claude/interesting-beaver-7ee19c` | `a76c4bd33dfcc0f8812f827b9fe71bc1ae2a7101` | 2026-06-30 | +0/0 |
| `claude/laughing-hopper-3l64s3` | `2a03b41bdc211e0f4e6eca8fa3f94c80bd6df2a2` | 2026-10-08 | +0/0 |
| `claude/lead-1050-standup-active-repos-2026-05-24` | `8388b7a8a8085d7f7c4424351930583f3c4b7ddf` | 2026-05-24 | +0/0 |
| `claude/lead-1089-kg-privacy-filter-2026-05-23` | `319fbd3f6fb7a2a81597fd6ab8ec570d90440ced` | 2026-05-23 | +0/0 |
| `claude/lead-1113-1114-cleanup-2026-05-24` | `da165f6605bda455dd5b4b8d1eadb720185e4088` | 2026-05-24 | +0/0 |
| `claude/lead-1117-completion-history-2026-05-28` | `453f40973b889263337c2f06086aaf043102b531` | 2026-05-28 | +0/0 |
| `claude/lead-1119-frontend-error-render-2026-05-27` | `644629b087a5d689066d36d871a7ab2b6d75cad0` | 2026-05-27 | +0/0 |
| `claude/lead-1121-update-document-slot-filling-2026-05-27` | `3e49e0c0cb48df07bf036ffc2bd5b83f219f051d` | 2026-05-27 | +0/0 |
| `claude/lead-1122-option-b-2026-05-27` | `ccd80eb81bd3f4905acea232ffcd18645523ffc9` | 2026-05-27 | +0/0 |
| `claude/lead-1459-setter-ratchet` | `a4f61938b8c48ba4c437fd7eb5c23597be2c95ba` | 2026-10-12 | +0/0 |
| `claude/lead-1595-capability-discovery-convert` | `63e24064265d9eeaab3ad31021899a0ca1ee8ce6` | 2026-10-11 | +0/0 |
| `claude/lead-1595-capability-discovery-fix` | `80723d9a84b983bfc87dace48c53f2147f12576f` | 2026-10-11 | +0/0 |
| `claude/lead-1771-defer-tier` | `271fccc5087bc00cb2c7b43549470ad7bf54d91a` | 2026-10-14 | +0/0 |
| `claude/lead-1771-invitation-edges` | `6462f821b791507673b49c4f5ca30dd2af9a9b71` | 2026-10-15 | +0/0 |
| `claude/lead-1771-pause-not-end` | `fe8be472d6322beae6e6a6b4ea099d2ad0bb8c5f` | 2026-10-15 | +0/0 |
| `claude/lead-1771-politeness-and-skip-flow` | `b2166ca63c30b976e7487c803e8e5b07664b80db` | 2026-10-15 | +0/0 |
| `claude/lead-1771-second-seam` | `f3d12e594b3eeb1254e0854ad0084e50e978b797` | 2026-10-15 | +0/0 |
| `claude/lead-1783-request-question` | `39dcb603d1ce0db2f2b1d708218f76057d1c2a86` | 2026-10-14 | +0/0 |
| `claude/lead-1843-please-request` | `196feeb23d6443fe824891943dc00f24e7bd83b4` | 2026-10-14 | +0/0 |
| `claude/lead-1886-carrier-held` | `1210d223fa1e3bf400f68f9cbd53b54ba1853e24` | 2026-10-07 | +0/0 |
| `claude/lead-1886b-router-consult-held` | `da0e452bda957b847ae8d5253af72399044ce8b3` | 2026-10-07 | +0/0 |
| `claude/lead-1965-iserror` | `54989e1ce520279914d7a292645fcb0ee8814ce4` | 2026-10-14 | +0/0 |
| `claude/lead-1965-strict-read` | `bbbe105ed1d6b47a96db5405689e57f860c8aba1` | 2026-10-08 | +0/0 |
| `claude/lead-1977-residue-rule` | `77c2b793334df70ed40dcc3b0975fa6e7513a8b9` | 2026-10-11 | +0/0 |
| `claude/lead-1977-step-2` | `aa08d51de0c7f7cde8c8b833c87b20d689ce3e9c` | 2026-10-11 | +0/0 |
| `claude/lead-1979-conversation-source-floor` | `39172d7838b1f522c3422149900ce9ee42405a72` | 2026-10-11 | +0/0 |
| `claude/lead-1982-pat-dual-write` | `56f8bd48701f8b0a5f85dfea5cab47f2c10c43a9` | 2026-10-11 | +0/0 |
| `claude/lead-1984-cxo-copy` | `8eb23661464f887c58ebbca7489512edd0ade437` | 2026-10-11 | +0/0 |
| `claude/lead-1984-lowercase-first` | `cb699e23bb28d71d7e94049b089120df72520d2f` | 2026-10-11 | +0/0 |
| `claude/lead-1984-topic-label` | `91719726c25700bc06611646619f6be985a40643` | 2026-10-11 | +0/0 |
| `claude/lead-2008-formats` | `7705f90f09dc3ee9dce74955de45bceaebc3ddd9` | 2026-10-15 | +0/0 |
| `claude/lead-2009-owner-not-null` | `ee085308bcd726e92f15760dd52d1b2ab88332ab` | 2026-10-14 | +0/0 |
| `claude/lead-2010-list-projects-offers` | `9b91dc0359869dcc4b2e80420c7d94724c85f2b1` | 2026-10-15 | +0/0 |
| `claude/lead-2011-unarmed-census` | `87b1e88384a9d5a6396f7c27eca1bb5f7f1f26c9` | 2026-10-14 | +0/0 |
| `claude/lead-2011-unarmed-census-b` | `94310057c71acdbc98cb0828ca0a4d79ce2cff60` | 2026-10-14 | +0/0 |
| `claude/lead-2013-kg-owner` | `600fd413724b5b6468f7cacd3622e604a7373116` | 2026-10-14 | +0/0 |
| `claude/lead-2014-items-check` | `ca51b607562bef2a4bab75a2cc49eb9b29f7eadb` | 2026-10-14 | +0/0 |
| `claude/lead-2017-disconnect-confirm` | `4c54ed4c3f65f7e0979ab1444ad957b4ea34b47a` | 2026-10-15 | +0/0 |
| `claude/lead-2019-delete-cap` | `f821aec219c1b7ac4ab41350d6a40b42af09579c` | 2026-10-15 | +0/0 |
| `claude/lead-2020-this-chat` | `cda2771fa66aa4ffa80826077debf75d57e361a1` | 2026-10-15 | +0/0 |
| `claude/lead-2024-single-offers` | `cdc42750b69db399b60ef14bb7e98d2b74f552e0` | 2026-10-15 | +0/0 |
| `claude/lead-2026-2028-invitation-prefix-and-dead-suggestions` | `f48df95e6d5218e89d113fee06f188a67b7b1347` | 2026-10-15 | +0/0 |
| `claude/lead-2029-stale-grant-settings` | `e0f18121ff10cd7587fd16b1a24faff5a5545635` | 2026-10-15 | +0/0 |
| `claude/lead-2030-multi-intent-offer-carry` | `b3812ec33cfd863f2397ad65c50fd624ea19ee5a` | 2026-10-15 | +0/0 |
| `claude/lead-2031-integrations-card-resolver` | `abc6969eba3b3342933e7140841670f41aba287f` | 2026-10-15 | +0/0 |
| `claude/lead-2033-nothing-running` | `49d4a5d0a07246cd40c5ce811b464be50d539f02` | 2026-10-15 | +0/0 |
| `claude/lead-2035-copy-and-reach` | `9f9faea01f377b9f6c1eabd9fc5a16290666ed37` | 2026-10-15 | +0/0 |
| `claude/lead-2035-write-offers-846` | `74ab8ebfd8fafe4d0468aef808ea1f0ed0bed178` | 2026-10-15 | +0/0 |
| `claude/lead-2037-stale-flag` | `931897757e6da200b8de1f110fd4f21721ab5d7f` | 2026-10-15 | +0/0 |
| `claude/lead-2037-test-toast-message` | `1404c79bf977c22717bbc39ce5845e5033d111fa` | 2026-10-15 | +0/0 |
| `claude/lead-2039-redirects-human-404` | `d2a73670f79b7aaea88bc3abfa5c6d5dbaa9f268` | 2026-10-15 | +0/0 |
| `claude/lead-2040-issues-scope-and-nothing-held` | `885d840fd57b7d40a35ea0da1804169a711deffb` | 2026-10-15 | +0/0 |
| `claude/lead-2041-write-offer-carry` | `a918ed576e8d725e3d57886fc79d6d920a011c7d` | 2026-10-15 | +0/0 |
| `claude/lead-2042a` | `98a80a3db1d1c07cbf356735e9ccef7abfdcaae7` | 2026-10-29 | +0/0 |
| `claude/lead-2132` | `6d726c52219c30d1e94af77f017e5a1871cf9688` | 2026-10-22 | +0/0 |
| `claude/lead-2132b` | `d71736363f2042d8f9878a505a8c65563bbe1b5a` | 2026-10-23 | +0/0 |
| `claude/lead-2132s2b` | `6bb0166264209f6637e604f61a234850f04239b7` | 2026-10-23 | +0/0 |
| `claude/lead-2132s3` | `7925b89b6158b07ab01ca1971e0ff29e6a1cdd96` | 2026-10-23 | +0/0 |
| `claude/lead-2151-attention` | `cc45320349081f837d7136a8bc04485e1f44fba1` | 2026-10-23 | +0/0 |
| `claude/lead-2151-status-gather` | `0793bc4d736cf5d5316de45f6692dc05bac70e99` | 2026-10-29 | +0/0 |
| `claude/lead-2184-pick` | `62f0adfff8fdc15e58235fa0bba50c9e7f01815e` | 2026-10-28 | +0/0 |
| `claude/lead-2184b` | `42b266ef7e157b7347694adcd21afdefa41e83c8` | 2026-10-29 | +0/0 |
| `claude/lead-2186-args` | `477fc4ba269a15a892c41074af2ee1595ed215b2` | 2026-10-28 | +0/0 |
| `claude/lead-2186-open1` | `f3e79bbcf60c1ff348653b769905b3254e0f9e8d` | 2026-10-28 | +0/0 |
| `claude/lead-2187-check-lifecycle` | `5f48c83f42f16c563f290fd3916f770df10dfac4` | 2026-10-28 | +0/0 |
| `claude/lead-2189` | `d02f9490722c329a6e6edce6f2b9e0092a0d55fa` | 2026-10-29 | +0/0 |
| `claude/lead-2194b` | `784f8ae1ca17dd06280e4f2b5a16c59a9e5f5a30` | 2026-10-29 | +0/0 |
| `claude/lead-2195` | `70574704207116765ff884130535a9629e99ac5c` | 2026-10-29 | +0/0 |
| `claude/lead-2195-entry` | `c2643c4ddc79bf8fac3d968c6b47cc14bf3ebec9` | 2026-10-29 | +0/4 |
| `claude/lead-2205` | `770406a58b1c1210f4f81d6c37fb05f57508bfd6` | 2026-10-29 | +0/0 |
| `claude/lead-2207` | `7eaddb6616ad017e20cde5eae42f5e487d06b97c` | 2026-10-29 | +0/0 |
| `claude/lead-2209` | `81019668960354d2693882d5b0ec6a0b586dad02` | 2026-10-29 | +0/0 |
| `claude/lead-2209b` | `bf6a7f9fc07d1f869609d27c98869207b5beea39` | 2026-10-30 | +0/0 |
| `claude/lead-2218` | `ef850b4a19d88677fefd72ccec3701a3e627a077` | 2026-10-31 | +0/0 |
| `claude/lead-2223` | `227478ac508895706f01e97ef3aa226b5e2b1c98` | 2026-10-30 | +0/0 |
| `claude/lead-2225` | `47a9f431dbecf471f6653d7c528af97603898e33` | 2026-10-30 | +0/0 |
| `claude/lead-2230` | `0766215ba7125341c2d2eea861d561db2a65b7d5` | 2026-10-30 | +0/0 |
| `claude/lead-2236` | `878e2441578e2314b8e91073ad24025437368ff5` | 2026-10-30 | +0/0 |
| `claude/lead-2236f` | `93bd29ccd794315bc3180f91d0549a7f03eed988` | 2026-10-30 | +0/0 |
| `claude/lead-2236n` | `6961a252a0722e53e33ad4408f25893a4b6298bb` | 2026-10-30 | +0/0 |
| `claude/lead-2237` | `a3b36457876bb9667f8066afeac76fced6b7bb9f` | 2026-10-30 | +0/0 |
| `claude/lead-2237b` | `99b263454397544b0f9d562249e65e97935924da` | 2026-10-30 | +0/0 |
| `claude/lead-2240` | `738c2e5f775580ad2cdd0818a901a62480a2c887` | 2026-10-30 | +0/0 |
| `claude/lead-2240b` | `fcac831ae66d4d303bce454b5441a11349feb6fd` | 2026-10-30 | +0/0 |
| `claude/lead-2241` | `241741b929403479d4ced296f1ec07913897897a` | 2026-10-31 | +0/0 |
| `claude/lead-2241-guard` | `35bb71b4e069281b4617f4aae37a9477ee3ee513` | 2026-10-31 | +0/0 |
| `claude/lead-888-end-vs-pause` | `80880b77725622e09827809fe12c2ee81e4a6db6` | 2026-10-15 | +0/0 |
| `claude/lead-888-word-map` | `69a0d9b3d5cb874fe6bac6fb1450a60f7344ffd3` | 2026-10-15 | +0/0 |
| `claude/lead-analysis-margin` | `de54cb5dafa5462c562f03350db6712f47af78d2` | 2026-10-14 | +0/0 |
| `claude/lead-catalog-description-batch-held` | `403893e26c4cbb7bc00707357fe6dfa1e6378268` | 2026-10-10 | +0/0 |
| `claude/lead-catalog-description-batch-held-v2` | `e83a45e4d0b01e2b953f2f46228db71c6935838d` | 2026-10-10 | +0/0 |
| `claude/lead-ci-concept-lines` | `8fffeaeee340450e4ce2276c2ee5be55d937adbd` | 2026-10-15 | +0/0 |
| `claude/lead-clear-todos-resolver-held` | `513519c357c53ff274192a6babe5ba57d1791fd5` | 2026-10-08 | +0/0 |
| `claude/lead-completion-history-3-held` | `fb119c9936cd244d2e2a0bc50af89d62228860a1` | 2026-10-11 | +0/0 |
| `claude/lead-cycle` | `1c9adf21651a64ef4ad699f4bf3c0ebf55df7738` | 2026-10-12 | +0/0 |
| `claude/lead-datamodel-refresh` | `1df05f7945d1f09383bcfc5356515e51ca101b73` | 2026-10-14 | +0/0 |
| `claude/lead-gh-actions-paths-filter-2026-05-27` | `836b905eabb176816c1db7ec9786f8d7767d6366` | 2026-05-27 | +0/0 |
| `claude/lead-h55` | `52166af2149559dd67261ab5177791cf5b068b86` | 2026-10-30 | +0/0 |
| `claude/lead-hold-test-b` | `4354e3ae04eb6aeef2a3bb9b55b6a9ca8a14451d` | 2026-10-23 | +0/0 |
| `claude/lead-item6-stale` | `1b3c7746f5c6ada1a0d4a3ee3bfadca31a16dd6b` | 2026-11-18 | +0/0 |
| `claude/lead-ledger-only` | `400b21addb1ad6d7f059cff0ec6a68ca55b84c81` | 2026-10-29 | +0/0 |
| `claude/lead-m2-test-infra-2026-05-24` | `e40c6b4182183ecee1937740180b4349c4b2bc21` | 2026-05-24 | +0/0 |
| `claude/lead-order-ledger` | `542a53d1c272e55b07a1855e09e80ac50d433410` | 2026-10-29 | +0/3 |
| `claude/lead-portfolio-last-literal` | `15b0b7f6cdbc51a195cbc9f8c7b1b217558c4320` | 2026-10-11 | +0/0 |
| `claude/lead-slack-search-investigation-2026-05-20` | `5d5150565f31c7d119084e11a6b22131c1b01a59` | 2026-05-23 | +0/0 |
| `claude/lead-status-priority-portfolio-held` | `8415b41a9b409dc0f9b685f80db72b37f1164533` | 2026-10-11 | +0/0 |
| `claude/lead-wire-cleanup-2026-05-24` | `e2f6ebf118f0c98b31e7db8147e54d6fa9b8bcd9` | 2026-05-24 | +0/0 |
| `claude/m0-conversational-glue` | `babb3df7169a48e0e37d984656104038706165b1` | 2026-03-04 | +0/0 |
| `claude/magical-jackson-40fc80` | `3988c76ad0dbf865a35a6ce48e581296ef6bfede` | 2026-06-20 | +0/0 |
| `claude/pa-cycle` | `a437586cc6c281f71f00e282379d7a57a86daf8c` | 2026-10-12 | +0/0 |
| `claude/peaceful-almeida-32a5f5` | `97d0f9b82ace4f7b4b966b8cd2a93b5444b8ab03` | 2026-06-07 | +0/0 |
| `claude/phase-f-flag-flip` | `fe38a29e6a7eedf85fabf3ce18ff9d95634e5f79` | 2026-04-28 | +0/0 |
| `claude/ppm-cycle` | `34aeb14378eab410543a79cecb438fd1f59f7afe` | 2026-10-12 | +0/0 |
| `claude/sad-buck-d383f4` | `5e2843ef556727aaac62fa807f76294ddf0f10fc` | 2026-06-10 | +0/0 |
| `claude/skunkworks-byoc-coordination` | `6f1c8d934c6052108fd32409c5ac856c9d79ed32` | 2026-05-17 | +0/0 |
| `claude/thirsty-varahamihira-14a4e1` | `b5cc1660dbf3af2f88b08bdfe08aff5946c2cfcb` | 2026-04-27 | +0/0 |
| `claude/ux-quick-wins-navigation-settings-015W99syFQ7b9HrV2WoB9S48` | `98e0132acc8d77752b075d6453e8c1a12277f5bb` | 2025-11-18 | +0/0 |
| `claude/ux-tranche3-feedback-accessibility-polish-015W99syFQ7b9HrV2WoB9S48` | `6dc7c368648b0189a7208d7ca0fd36a24d827a40` | 2025-11-16 | +0/0 |
| `claude/vibrant-bell-5ddc92` | `24ba78f5c4c850dede44bef3c80cd13568bb0ea2` | 2026-04-27 | +0/0 |
| `claude/web-cycle` | `c1ffc0ea807245d267a470bc9ed7aea6a7d602db` | 2026-10-12 | +0/0 |
| `feat/auth-ui-login-393` | `1915b6686041c18cabecb09830d85d355e60bb02` | 2025-11-24 | +0/5 |
| `feat/setup-detection-388` | `2b79a05bef828abd59e70d9d75f26b9568ce79cc` | 2025-11-24 | +0/0 |
| `feature/infr-maint-refactor-385-backup` | `275333a4505b89a153c2f6526c274f8b11e5f80b` | 2025-11-24 | +0/0 |
| `feature/pm-033d-core-coordination` | `504aea85ae9342d6aae3df97edd9a58beffdd9b1` | 2025-08-15 | +0/0 |
| `feature/pm-033d-testing-ui` | `3624db16bcb71ea20c77e9657d3f38c3f33b344a` | 2025-08-15 | +0/0 |
| `fix/391-learning-dark-mode` | `38b7c942d000a69ae257abc0db48d96a282c32e2` | 2025-11-24 | +0/0 |
| `fix/version-and-venv-docs` | `43698430ad2aaea309c5bf9b938fe22eea6fb1ea` | 2025-11-24 | +0/0 |
| `pa/first-session` | `1642e7eb946fae9a88325df12fa062bd4cfb7870` | 2026-03-30 | +0/0 |
| `pard/health-gate-stale-read` | `e59adfade331b7c56809d00c6f984cd9c8567181` | 2026-10-07 | +0/0 |
| `pm-011-file-analysis-integration` | `8cb6616d3feed2ba9375a3425db31e65a4364696` | 2025-06-27 | +0/0 |
| `pm-011-testing-round-2` | `6861995bed82ce94877b7356f2c2859c5de60528` | 2025-06-24 | +0/0 |
| `test-coverage-augmentation` | `ef2aac691ac43e52df3c43643069a103105252ed` | 2025-08-19 | +0/0 |

## B. Snapshot names (6)

| Branch | Tip SHA | Last commit | Commits not on main |
|---|---|---|---|
| `demo-stable-0.1.1` | `7022806d6aba5819d8ae6f3279f24797b38d6d59` | 2025-06-14 | +0/0 |
| `demo-stable-0.1.1-restored` | `7c5f1b7f96091d1c4ff61355d74406d46d4ef9c9` | 2026-03-24 | +2/23 |
| `demo-stable-pm-008` | `e80bb9753e7927843e028f73f7cd8e51b7e3c041` | 2025-06-14 | +0/0 |
| `main-backup-before-pm011-merge` | `cdaa4afaf90e645863c20d240d4b0ec41cd2b597` | 2025-06-21 | +0/0 |
| `main-old` | `1ad7a8cb38948f0711f62194537d1e02d3e3900c` | 2025-10-26 | +2/406 |
| `preserve-docs-20250622` | `f3f1824476db4eed32988890c751c05d68cf2cd2` | 2025-06-23 | +0/0 |

## C. xian's (2)

| Branch | Tip SHA | Last commit | Commits not on main |
|---|---|---|---|
| `xian-drafts-2026-07-01` | `4f3932df46bc1c3e49cfaea66ffc501d90b895b5` | 2026-07-01 | +2/6 |
| `xian-local-main-2026-07-01` | `57d3f585b1c7ceb245391670b5b4a1dcbf5d7d22` | 2026-06-30 | +1/5 |

## D. Lead's, no commits on main (16)

| Branch | Tip SHA | Last commit | Commits not on main |
|---|---|---|---|
| `claude/lead-1943-clear-todos-resolver` | `6fd438bba01aeefb1ec8ec4019412bac50f157dc` | 2026-10-14 | +6/6 |
| `claude/lead-1970-framing-prompt-held` | `075e5603ded09f86463b6254de49d15a04646bc0` | 2026-10-10 | +1/1 |
| `claude/lead-1984-status-description` | `68aa9392a9bb6e80f454c80c1007655cd0104ad2` | 2026-10-11 | +1/1 |
| `claude/lead-2132L` | `faf695f665f6cfded8de8dc64d41d7dd87c9dd1a` | 2026-10-23 | +1/1 |
| `claude/lead-2132r` | `2669005231c68941b78af58a64a3397bf15d10b9` | 2026-10-22 | +6/6 |
| `claude/lead-2132s4` | `bae8023dd892e0078dac9d8796d437670f5dee37` | 2026-10-23 | +1/1 |
| `claude/lead-2184c` | `041fe4d9b5ffb70c1a581ea69088a5fc0ce3a933` | 2026-10-29 | +3/3 |
| `claude/lead-2195a` | `9dbace1b757d919c2ace0ef42006379d76765568` | 2026-10-30 | +1/1 |
| `claude/lead-2195b` | `5b24721162c587941324e849306402275cc956a1` | 2026-10-29 | +2/2 |
| `claude/lead-2195c` | `c59c470b26dbb49a50975d490c26e62a8f7a9db8` | 2026-10-29 | +1/1 |
| `claude/lead-2225b` | `f8baed75b22615a1aefac742414e008f64c99832` | 2026-10-30 | +1/1 |
| `claude/lead-catalog-order` | `f33975dbaff8a056e095ba064b294d415878ae6d` | 2026-10-29 | +1/1 |
| `claude/lead-order-ledger-plus-entry` | `6c74aee4fe0b773e5f82471415354612b65aae3d` | 2026-10-29 | +1/1 |
| `claude/lead-restarter` | `33573ddb7d32d97b8bd2dcd41eb1fed9ec159675` | 2026-10-21 | +6/6 |
| `claude/lead-restarter-1b` | `64d611798ea5826f13b0a90cf1faf77bf0c75716` | 2026-10-22 | +7/7 |
| `claude/lead-spp-portfolio-wip` | `5bf091356f7ae147ed4a6c30491d8dccae32b70e` | 2026-10-11 | +1/1 |

## E. Others with commits not on main (9)

| Branch | Tip SHA | Last commit | Commits not on main |
|---|---|---|---|
| `experiment/cloud-duty-cycle-probe` | `be9f60a0f9ac51b8f81895318c84efb8c981cb58` | 2026-10-04 | +3/3 |
| `flyio-new-files` | `7de5f361d90f83b089722ef44a7e19f65813b198` | 2026-07-10 | +1/1 |
| `gh-pages` | `2602a4dbebe1892f5eeb0af995124485cb60dd7f` | 2025-08-08 | +9/9 |
| `master` | `46d6762a203e0e44cc246617a49f778081f89b13` | 2026-03-29 | +3/3 |
| `ops/restarter` | `57c8a2da636f2d78f31dd9ad9026289bc4936863` | 2026-10-23 | +10/10 |
| an outside contributor's branch (name withheld) | `87a177b64665e7369acee845d3ef8642ab0bf430` | 2025-12-02 | +1/1 |
| `verification/ci-test-1758852617` | `6a3ac82b298477f1a93bec849a9f33260297a2ca` | 2025-09-25 | +1/1 |
| `wip/1595-complete-todo-entry` | `30810420902082fdfc679469299d57e8f2bb56f7` | 2026-10-04 | +1/1 |
| `wip/rail-owns-rail-keys` | `cf740338ee5daf6ab13f21427939cd2bf024c761` | 2026-10-04 | +1/1 |

## Readings after the list (2026-12-03)

- **Groups D and E, Lead's 19** (Lead 01M8YAHZTV; reading in `dev/2026/12/03/lead-reading-of-sweep-groups-D-and-E.md`): delete 11, keep 8. The 8 kept are held candidates on open issues: `claude/lead-1970-framing-prompt-held`, `claude/lead-1984-status-description`, `claude/lead-2184c`, `claude/lead-2195a`, `claude/lead-2195b`, `claude/lead-2195c`, `claude/lead-2132s4` and `claude/lead-catalog-order`.
- **Group E, the rest:** CIO deletes its own `experiment/cloud-duty-cycle-probe`. `gh-pages`, `master`, `flyio-new-files` and `verification/ci-test-1758852617` have no live owner, so they are deleted. The outside contributor's branch stays xian's call.
- `branch-sweep-delete-DE.txt` holds those 16 names. Groups B and C stay xian's, by name.
- **`claude/lead-catalog-order` moved from keep to delete.** Arch's 01M8YAMB66 says the 10-29 18:57 sort ruling was superseded at 19:39 that evening by the ordering ledger, which is on main in `router_catalog_order.py`. `branch-sweep-delete-DE.txt` now has 17 names, and Lead keeps 7.
- **`claude/lead-1984-status-description` and `claude/lead-2184c` moved from keep to delete** (Lead 01M8YGAVNF, after re-reading issues 1984 and 2184). `branch-sweep-delete-DE.txt` now has 19 names. Lead keeps 5: `claude/lead-1970-framing-prompt-held`, `claude/lead-2195a`, `claude/lead-2195b`, `claude/lead-2195c` and `claude/lead-2132s4`.
