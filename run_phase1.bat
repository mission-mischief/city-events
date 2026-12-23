@echo off
echo ============================================
echo  City Events - Phase 1: Sitemap Discovery
echo ============================================
echo.
echo This will check all ~13,700 US city websites for sitemaps.
echo It resumes automatically if you stop and restart.
echo Expected runtime: 4-8 hours depending on your connection.
echo.
echo Output: sitemap_status.csv
echo.
pause

cd /d "%~dp0"
python phase1_check_sitemaps.py

echo.
echo ============================================
echo  Phase 1 complete.
echo  Next steps:
echo    1. git add sitemap_status.csv
echo    2. git commit -m "feat: add phase1 sitemap_status.csv"
echo    3. git push
echo    4. Trigger the workflow manually in GitHub Actions
echo ============================================
echo.
pause
