# Publish this portfolio project

Extract the ZIP into its own folder. Open PowerShell in the folder containing README.md. Keep the existing private automation folder separate. Review the project before publishing. No live firewall or credentials are needed.

## Create the first commit

Install Git for Windows and Python 3.11 or newer. Confirm Git has the author name and email you intend to publish. A GitHub noreply email is an option.

```powershell
py -m unittest discover -s tests -v
git init -b main
git add -- .gitignore .github/workflows/checks.yml README.md SECURITY.md PUBLISH.md client.py opnsense_aliases.py opnsense_inventory.py opnsense_policies.py Test-Lab.ps1 tests/test_lab.py docs/*.md diagrams/*.svg evidence/live-view.csv
git diff --cached --stat
git diff --cached
```

Check the staged list against the extracted files. Ensure it contains only the 19 intended files, including the hidden workflow and ignore file. Press q to exit the Git pager. Stop if anything private appears. After review run the following.

```powershell
git commit -m "Document and automate the OPNsense IT and OT segmentation lab"
```

## Publish to GitHub

Create an empty repository named `opnsense-it-ot-lab` at [GitHub](https://github.com/new). Skip initialization with README, license and gitignore. Choose private for a first review if preferred. Use your own repository URL.

```powershell
$owner = Read-Host "GitHub username"
git remote add origin "https://github.com/$owner/opnsense-it-ot-lab.git"
git push -u origin main
```

If GitHub rejects the workflow file, check the sign-in permissions for writing workflows. Do not embed tokens in Git URLs. Verify the README diagrams, documentation links, evidence CSV and the Actions result. When ready, choose the intended visibility. No license was selected for you.

**Suggested description**

VirtualBox lab demonstrating IPv4 segmentation between IT, OT and an industrial DMZ with OPNsense, Python API automation and firewall log evidence.

**Suggested topics**

`opnsense` `network-segmentation` `ot-security` `firewall` `virtualbox` `python` `powershell` `homelab`
