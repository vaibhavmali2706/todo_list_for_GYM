document.addEventListener('DOMContentLoaded', () => {
    const checkboxes = document.querySelectorAll('.task-checkbox');
    const taskItems = document.querySelectorAll('.task-item');
    const percentageText = document.querySelector('.percentage');
    const circlePath = document.querySelector('.circle');
    const dateHeader = document.querySelector('.date-header');
    const interactiveCards = document.querySelectorAll('.interactive-card');

    // Initial progress calculation
    updateProgress();

    // 1. Interactive 3D Card Effect
    interactiveCards.forEach(card => {
        card.addEventListener('mousemove', (e) => {
            const rect = card.getBoundingClientRect();
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;
            
            const centerX = rect.width / 2;
            const centerY = rect.height / 2;
            
            const rotateX = ((y - centerY) / centerY) * -10; // Max rotation 10deg
            const rotateY = ((x - centerX) / centerX) * 10;
            
            card.style.transform = `rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;
        });

        card.addEventListener('mouseleave', () => {
            card.style.transform = `rotateX(0) rotateY(0)`;
        });
    });

    // 2. Dynamic Dates and Day Calculation
    function updateDateTime() {
        const now = new Date();
        const timeString = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true });
        const dateString = now.toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' });
        
        const timeDisplay = document.getElementById('current-date-time');
        if (timeDisplay) {
            timeDisplay.textContent = `${dateString} - ${timeString}`;
        }
    }

    function calculateDay() {
        if (!dateHeader) return;
        const startDateStr = dateHeader.dataset.startDate;
        if (startDateStr) {
            const startDate = new Date(startDateStr);
            const now = new Date();
            
            // Set both dates to midnight to compare days accurately
            startDate.setHours(0, 0, 0, 0);
            const today = new Date(now);
            today.setHours(0, 0, 0, 0);
            
            const diffTime = Math.abs(today - startDate);
            const diffDays = Math.floor(diffTime / (1000 * 60 * 60 * 24)) + 1; // +1 because start day is Day 1
            
            const dayNumberEl = document.getElementById('day-number');
            if (dayNumberEl) {
                dayNumberEl.textContent = diffDays;
            }
        }
    }

    setInterval(updateDateTime, 1000);
    updateDateTime();
    calculateDay();

    // 3. Task Toggling
    checkboxes.forEach(checkbox => {
        checkbox.addEventListener('change', async function(e) {
            e.preventDefault();
            
            const taskItem = this.closest('.task-item');
            const taskId = taskItem.dataset.taskId;
            const isChecked = this.checked;

            try {
                // Send update to server
                const response = await fetch(`/api/toggle_task/${taskId}`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    }
                });

                if (response.ok) {
                    const data = await response.json();
                    
                    // Update UI based on server response
                    if (data.completed) {
                        taskItem.classList.add('completed');
                        this.checked = true;
                        
                        // Small visual pop for motivation
                        taskItem.style.transform = 'scale(1.02)';
                        setTimeout(() => taskItem.style.transform = '', 200);
                    } else {
                        taskItem.classList.remove('completed');
                        this.checked = false;
                    }
                    
                    updateProgress();
                } else {
                    // Revert UI on failure
                    this.checked = !isChecked;
                    console.error('Failed to update task');
                }
            } catch (error) {
                // Revert UI on error
                this.checked = !isChecked;
                console.error('Error:', error);
            }
        });
    });

    function updateProgress() {
        const totalTasks = document.querySelectorAll('.task-checkbox').length;
        if (totalTasks === 0) return;

        const completedTasks = document.querySelectorAll('.task-checkbox:checked').length;
        const percentage = Math.round((completedTasks / totalTasks) * 100);

        // Update Text
        if (percentageText) {
            percentageText.textContent = `${percentage}%`;
        }

        // Update Circle Dasharray
        // The stroke-dasharray has a total length of 100
        if (circlePath) {
            circlePath.setAttribute('stroke-dasharray', `${percentage}, 100`);
            
            // Change color based on completion
            const chart = document.querySelector('.circular-chart');
            if (percentage === 100) {
                chart.classList.remove('cyan');
                chart.classList.add('violet');
                circlePath.style.stroke = 'var(--violet)';
            } else {
                chart.classList.remove('violet');
                chart.classList.add('cyan');
                circlePath.style.stroke = 'var(--cyan)';
            }
        }
    }
});
