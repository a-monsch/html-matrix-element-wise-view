document.addEventListener('DOMContentLoaded', () => {
    // --- CONFIGURATION ---
    const isSetupMode = false;
    // --- END CONFIGURATION ---

    // DOM Elements
    const heatmapSelect = document.getElementById('heatmap-select');
    const mainContent = document.getElementById('main-content');
    const heatmapContainer = document.getElementById('heatmap-container');
    const heatmap = document.getElementById('heatmap');
    const gridContainer = document.getElementById('grid-container');
    const subwindow = document.getElementById('subwindow');

    // State variables
    let lockedCell = null;
    let plotMapping = {};
    let currentGridConfig = {};
    let currentScale = 1.0;

    // --- INITIALIZATION ---
    fetch('plot_mapping.json')
        .then(response => response.json())
        .then(data => {
            plotMapping = data;
            populateHeatmapSelect();
            const heatmapKeys = Object.keys(plotMapping.heatmaps);
            if (heatmapKeys.length > 0) {
                const firstHeatmapName = heatmapKeys[0];
                heatmapSelect.value = firstHeatmapName;
                loadAndDisplayHeatmap(firstHeatmapName);
            } else {
                console.error("No heatmaps found in plot_mapping.json");
                heatmap.alt = "No heatmaps configured.";
            }
        })
        .catch(error => {
            console.error('Error loading or parsing plot_mapping.json:', error);
            heatmap.alt = "Error: Could not load plot_mapping.json.";
        });

    /**
     * ROBUST heatmap loading function to prevent cross-browser race conditions.
     * It attaches event listeners BEFORE setting the image source.
     * @param {string} heatmapName - The key of the heatmap in plot_mapping.json.
     */
    function loadAndDisplayHeatmap(heatmapName) {
        const selectedHeatmap = plotMapping.heatmaps[heatmapName];
        if (!selectedHeatmap || !selectedHeatmap.image) {
            console.error(`Could not find heatmap data or image for: ${heatmapName}`);
            heatmap.alt = `Could not load data for ${heatmapName}`;
            return;
        }

        currentGridConfig = JSON.parse(JSON.stringify(selectedHeatmap.grid));

        // 1. Attach the onload listener FIRST.
        heatmap.onload = () => {
            updateLayout();
            if (isSetupMode) {
                populateSetupControls();
            }
        };
        // Also handle potential loading errors
        heatmap.onerror = () => {
            console.error("Failed to load image:", selectedHeatmap.image);
            heatmap.alt = `Error: Could not load image at ${selectedHeatmap.image}`;
        };

        // 2. Set the src attribute LAST. This triggers the browser to load the image.
        heatmap.src = selectedHeatmap.image;
    }

    function populateHeatmapSelect() {
        Object.keys(plotMapping.heatmaps).forEach(heatmapName => {
            const option = document.createElement('option');
            option.value = heatmapName;
            option.textContent = heatmapName;
            heatmapSelect.appendChild(option);
        });
    }

    // --- LAYOUT AND GRID RENDERING ---
    function updateLayout() {
        if (!heatmap.naturalWidth) return;
        const containerWidth = mainContent.clientWidth;
        const containerHeight = mainContent.clientHeight;
        const subwindowReservedSpace = 440; 
        const maxHeatmapWidth = containerWidth - subwindowReservedSpace;
        const scaleByHeight = containerHeight / heatmap.naturalHeight;
        const scaleByWidth = maxHeatmapWidth / heatmap.naturalWidth;
        currentScale = Math.min(scaleByHeight, scaleByWidth, 1);
        currentScale = Math.max(0.1, currentScale); // Safety floor
        const scaledWidth = heatmap.naturalWidth * currentScale;
        const scaledHeight = heatmap.naturalHeight * currentScale;
        heatmap.style.width = `${scaledWidth}px`;
        heatmap.style.height = `${scaledHeight}px`;
        heatmapContainer.style.width = `${scaledWidth}px`;
        heatmapContainer.style.height = `${scaledHeight}px`;
        
        createGrid();
    }

    function createGrid() {
        gridContainer.innerHTML = '';
        if (!currentGridConfig || !currentGridConfig.width) return;
        
        const gridX = currentGridConfig.startX * currentScale;
        const gridY = currentGridConfig.startY * currentScale;
        const gridWidth = currentGridConfig.width * currentScale;
        const gridHeight = currentGridConfig.height * currentScale;
        
        gridContainer.style.left = `${gridX}px`;
        gridContainer.style.top = `${gridY}px`;
        gridContainer.style.width = `${gridWidth}px`;
        gridContainer.style.height = `${gridHeight}px`;
        
        const { rows, cols } = currentGridConfig;
        if (!rows || !cols) return;
        
        const cellWidth = gridWidth / cols;
        const cellHeight = gridHeight / rows;
        
        for (let row = 0; row < rows; row++) {
            for (let col = 0; col < cols; col++) {
                const cell = document.createElement('div');
                cell.className = 'grid-cell';
                cell.style.left = `${col * cellWidth}px`;
                cell.style.top = `${row * cellHeight}px`;
                cell.style.width = `${cellWidth}px`;
                cell.style.height = `${cellHeight}px`;
                
                cell.dataset.varY = plotMapping.variables[row];
                cell.dataset.varX = plotMapping.variables[col];
                
                // --- MODIFICATION START ---
                // Upper Triangle condition: row index is less than column index
                const isUpperTriangle = row < col;

                if (!isSetupMode) {
                    // Only add interactions if it is NOT the upper triangle
                    if (!isUpperTriangle) {
                        cell.addEventListener('mouseenter', handleMouseEnter);
                        cell.addEventListener('mouseleave', handleMouseLeave);
                        cell.addEventListener('click', handleClick);
                    } else {
                        // Optional: Ensure the cursor doesn't change and clicks pass through
                        cell.style.pointerEvents = 'none';
                        cell.style.cursor = 'default';
                    }
                }
                // --- MODIFICATION END ---
                
                gridContainer.appendChild(cell);
            }
        }
        
        // Setup mode lines are drawn independently, so this remains visually correct for alignment
        if (isSetupMode) {
            drawSetupGridLines(gridWidth, gridHeight, rows, cols);
        }
    }

    function drawSetupGridLines(gridWidth, gridHeight, rows, cols) {
        for (let i = 1; i < rows; i++) {
            const line = document.createElement('div'); line.className = 'setup-grid-line'; line.style.top = `${i * (gridHeight / rows)}px`; line.style.left = '0'; line.style.width = '100%'; line.style.height = '1px'; gridContainer.appendChild(line);
        }
        for (let i = 1; i < cols; i++) {
            const line = document.createElement('div'); line.className = 'setup-grid-line'; line.style.left = `${i * (gridWidth / cols)}px`; line.style.top = '0'; line.style.height = '100%'; line.style.width = '1px'; gridContainer.appendChild(line);
        }
    }

    // --- USER INTERACTION (NORMAL MODE) ---
    function handleMouseEnter(event) { if (!lockedCell) showSubwindow(event.target); }
    function handleMouseLeave() { if (!lockedCell) hideSubwindow(); }
    function handleClick(event) {
        const clickedCell = event.currentTarget;
        if (lockedCell === clickedCell) {
            lockedCell.classList.remove('locked');
            lockedCell = null;
            hideSubwindow();
        } else {
            if (lockedCell) lockedCell.classList.remove('locked');
            lockedCell = clickedCell;
            lockedCell.classList.add('locked');
            showSubwindow(lockedCell);
        }
    }
    
    function createImage(src) {
        const img = document.createElement('img');
        const promise = new Promise((resolve, reject) => {
            img.onload = () => resolve(img);
            img.onerror = () => reject(new Error(`Failed to load image: ${src}`));
        });
        img.src = src;
        return { img, promise };
    }

    function hideSubwindow() { subwindow.style.display = 'none'; }
    
    async function showSubwindow(cell) {
        const varY = cell.dataset.varY;
        const varX = cell.dataset.varX;
        const selectedHeatmapName = heatmapSelect.value;
        
        subwindow.innerHTML = '';
        const imagePromises = [];
        const images = {};

        const prefitSource = plotMapping.plots.prefit[varX === varY ? '1d' : '2d'][varX === varY ? varX : [varX, varY].sort().join('_')];
        const postfitSource = plotMapping.plots.postfit[varX === varY ? '1d' : '2d'][varX === varY ? varX : [varX, varY].sort().join('_')];
        
        let gofPlotType = null;
        if (selectedHeatmapName.includes('gof_KS')) {
            gofPlotType = 'gof_KS';
        } else if (selectedHeatmapName.includes('gof_AD')) {
            gofPlotType = 'gof_AD';
        } else if (selectedHeatmapName.includes('gof')) {
            gofPlotType = 'gof';
        }

        let gofSource = null;
        if (gofPlotType) {
            const gofPlots = plotMapping.plots[gofPlotType];
            const dim = (varX === varY) ? '1d' : '2d';
            const key = (dim === '1d') ? varX : [varX, varY].sort().join('_');
            gofSource = gofPlots[dim][key];
        }

        if (prefitSource) {
            const { img, promise } = createImage(prefitSource);
            images.prefit = img;
            imagePromises.push(promise);
        }
        if (postfitSource) {
            const { img, promise } = createImage(postfitSource);
            images.postfit = img;
            imagePromises.push(promise);
        }
        if (gofSource) {
            const { img, promise } = createImage(gofSource);
            images.gof = img;
            imagePromises.push(promise);
        }

        if (imagePromises.length === 0) return;

        if (images.gof) {
            const topRow = document.createElement('div');
            topRow.className = 'subwindow-row';
            
            if (images.prefit) topRow.appendChild(images.prefit);
            topRow.appendChild(images.gof);
            
            subwindow.appendChild(topRow);
            if (images.postfit) subwindow.appendChild(images.postfit);
        } 
        else {
            if (images.prefit) subwindow.appendChild(images.prefit);
            if (images.postfit) subwindow.appendChild(images.postfit);
        }
        
        subwindow.style.visibility = 'hidden';
        subwindow.style.display = 'flex';

        try {
            await Promise.all(imagePromises);
            requestAnimationFrame(() => {
                positionSubwindow();
                subwindow.style.visibility = 'visible';
            });

        } catch (error) {
            console.error("Error loading subwindow images:", error);
            hideSubwindow();
        }
    }
    
    function positionSubwindow() {
        const margin = 15;
        const winWidth = window.innerWidth;
        const winHeight = window.innerHeight;
        const subWidth = subwindow.offsetWidth;
        const subHeight = subwindow.offsetHeight;

        const heatmapRect = heatmapContainer.getBoundingClientRect();

        let newLeft = heatmapRect.right + margin;
        if (newLeft + subWidth > winWidth - margin) {
            newLeft = heatmapRect.left - subWidth - margin;
        }
        newLeft = Math.max(margin, newLeft);

        let newTop = heatmapRect.top;
        if (newTop + subHeight > winHeight - margin) {
            newTop = winHeight - subHeight - margin;
        }
        newTop = Math.max(margin, newTop);

        subwindow.style.left = `${newLeft}px`;
        subwindow.style.top = `${newTop}px`;
    }

    // --- EVENT LISTENERS ---
    heatmapSelect.addEventListener('change', (event) => loadAndDisplayHeatmap(event.target.value));
    
    // THE CONFLICTING LINE HAS BEEN REMOVED FROM HERE
    
    function debounce(func, wait) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => func(...a), wait); }; }
    window.addEventListener('resize', debounce(updateLayout, 150));

    // --- SETUP MODE LOGIC (Unchanged) ---
    if (isSetupMode) {
        const setupControls = document.getElementById('setup-controls');
        const startXInput = document.getElementById('startX'); const startYInput = document.getElementById('startY');
        const widthInput = document.getElementById('width'); const heightInput = document.getElementById('height');
        const updateBtn = document.getElementById('update-preview-btn'); const copyBtn = document.getElementById('copy-config-btn');
        const copyFeedback = document.getElementById('copy-feedback');
        setupControls.style.display = 'block'; gridContainer.classList.add('setup-mode');

        function populateSetupControls() {
            if (currentGridConfig) {
                startXInput.value = Math.round(currentGridConfig.startX); startYInput.value = Math.round(currentGridConfig.startY);
                widthInput.value = Math.round(currentGridConfig.width); heightInput.value = Math.round(currentGridConfig.height);
            }
        }
        
        heatmap.addEventListener('load', populateSetupControls);
        updateBtn.addEventListener('click', () => {
            currentGridConfig.startX = parseFloat(startXInput.value); currentGridConfig.startY = parseFloat(startYInput.value);
            currentGridConfig.width = parseFloat(widthInput.value); currentGridConfig.height = parseFloat(heightInput.value);
            updateLayout();
        });
        copyBtn.addEventListener('click', () => {
            const configToCopy = {
                startX: parseFloat(startXInput.value), startY: parseFloat(startYInput.value),
                width: parseFloat(widthInput.value), height: parseFloat(heightInput.value),
                rows: currentGridConfig.rows, cols: currentGridConfig.cols
            };
            const configString = JSON.stringify(configToCopy, null, 2);
            navigator.clipboard.writeText(configString).then(() => {
                copyFeedback.textContent = 'Copied!'; setTimeout(() => { copyFeedback.textContent = ''; }, 2000);
            }).catch(err => {
                copyFeedback.textContent = 'Error!'; console.error('Failed to copy text: ', err);
            });
        });
    }
});
