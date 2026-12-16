
document.addEventListener('DOMContentLoaded', () => {

   
   
    // ----------------------------------
    // 1. Dashboard Sales Activity Chart
    // ----------------------------------
const chart = document.getElementById('salesChart');
const salesDataElement = document.getElementById('sales-data');

let salesData = {};

if (salesDataElement) {
    try {
        salesData = JSON.parse(salesDataElement.textContent);
    } catch (error) {
        console.error('Unable to read dashboard sales data:', error);
    }
}

if (chart && salesData && typeof salesData === 'object') {

        const entries = Object.entries(salesData)
            .sort((a, b) => a[0].localeCompare(b[0]));

        const labels = entries.map(([day]) => {
            const [year, month, date] = day.split('-');
            return `${date}/${month}`;
        });

        const revenue = entries.map(([, amount]) => {
            const value = Number(amount);
            return Number.isFinite(value) ? value : 0;
        });

        if (entries.length === 0) {
            chart.textContent = 'No sales activity available.';
        } else {

            const width = 700;
            const height = 300;
            const left = 75;
            const right = 25;
            const top = 25;
            const bottom = 245;

            const plotWidth = width - left - right;
            const plotHeight = bottom - top;

            const maxRevenue = Math.max(...revenue, 100);
            const yMaximum = Math.ceil(maxRevenue / 500) * 500 || 500;

            const xPosition = index =>
                left + (index * plotWidth / Math.max(entries.length - 1, 1));

            const yPosition = value =>
                bottom - (value / yMaximum) * plotHeight;

            const points = revenue.map((value, index) =>
                `${xPosition(index)},${yPosition(value)}`
            ).join(' ');

            const grid = Array.from({ length: 5 }, (_, index) => {
                const value = yMaximum * index / 4;
                const y = yPosition(value);

                return `
                    <line x1="${left}" y1="${y}"
                          x2="${width - right}" y2="${y}"
                          stroke="#edf1ed" />

                    <text x="${left - 12}" y="${y + 5}"
                          text-anchor="end"
                          fill="#87938b" font-size="12">
                        ₹${Math.round(value).toLocaleString('en-IN')}
                    </text>
                `;
            }).join('');

            const dateLabels = labels.map((label, index) => `
                <text x="${xPosition(index)}" y="275"
                      text-anchor="middle"
                      fill="#87938b" font-size="12">
                    ${label}
                </text>
            `).join('');

            const markers = revenue.map((value, index) => `
                <circle cx="${xPosition(index)}"
                        cy="${yPosition(value)}"
                        r="5"
                        fill="#176b4b">
                    <title>${labels[index]}: ₹${value.toLocaleString('en-IN')}</title>
                </circle>
            `).join('');

            chart.innerHTML = `
                <svg viewBox="0 0 ${width} ${height}"
                     width="100%"
                     role="img"
                     aria-label="Daily sales revenue for the last seven days">

                    ${grid}

                    <polyline
                        points="${points}"
                        fill="none"
                        stroke="#176b4b"
                        stroke-width="3"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                    />

                    ${markers}
                    ${dateLabels}

                </svg>
            `;
        }
    }

    // ----------------------------------
    // 2. Add Sale Item
    // ----------------------------------

    const add = document.getElementById('addSaleLine');

    if (add) {

        add.addEventListener('click', () => {

            const first = document.querySelector('.sale-line');

            if (!first) return;

            const clone = first.cloneNode(true);

            clone.querySelector('select').value = '';
            clone.querySelector('input').value = '';

            const remove = document.createElement('button');

            remove.type = 'button';
            remove.className = 'action-link danger-link';
            remove.textContent = 'Remove';

            remove.addEventListener('click', () => {
                clone.remove();
            });

            clone.appendChild(remove);

            document.getElementById('saleLines').appendChild(clone);
        });
    }


    // ----------------------------------
    // 3. Intelligence Explanation Dialog
    // ----------------------------------

    const dialog = document.getElementById('explainDialog');

    if (dialog) {

        document.querySelectorAll('.explain-btn').forEach(btn => {

            btn.addEventListener('click', () => {

                document.getElementById('explainText').textContent =
                    btn.dataset.explanation;

                dialog.showModal();
            });
        });

        const closeButton = document.getElementById('closeExplain');

        if (closeButton) {

            closeButton.addEventListener('click', () => {
                dialog.close();
            });
        }
    }

});
