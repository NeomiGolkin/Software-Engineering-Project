# תיקון תצוגת החצים

## הבעיה
החצים לא מצטיירים נכון - הם לא צמודים למסגרת הישות ולא נראים טוב.

## הפתרון הזמני שנסינו
ניסינו לחשב את נקודת החיתוך עם מסגרת הישות, אבל זה מורכב מדי.

## הפתרון הפשוט (מומלץ)

במקום לחשב חיתוכים, אפשר להשתמש ב-SVG markers שמתנהגים כמו חצים אמיתיים!

הוסיפי את הקוד הזה בתחילת ה-SVG:

```jsx
        <svg
          style={{...}}
        >
          {/* הגדרת החצים כ-markers */}
          <defs>
            <marker
              id="triangle-arrow"
              markerWidth="10"
              markerHeight="10"
              refX="9"
              refY="3"
              orient="auto"
              markerUnits="strokeWidth"
            >
              <path d="M0,0 L0,6 L9,3 z" fill="orange" />
            </marker>
            
            <marker
              id="circle-arrow"
              markerWidth="10"
              markerHeight="10"
              refX="5"
              refY="5"
              orient="auto"
            >
              <circle cx="5" cy="5" r="4" fill="none" stroke="orange" strokeWidth="2" />
            </marker>
          </defs>

          <g style={{ pointerEvents: "auto" }}>
            {renderAttributeLines()}
            {renderRelationLines()}
          </g>
        </svg>
```

ואז בקו עצמו, פשוט תוסיפי את ה-marker:

```jsx
<line
  x1={x1}
  y1={y1}
  x2={x2}  // מרכז הישות
  y2={y2}
  stroke="white"
  strokeWidth="2"
  markerEnd={edgeType === 'triangle' ? 'url(#triangle-arrow)' : edgeType === 'circle' ? 'url(#circle-arrow)' : 'none'}
  onClick={(e) => handleEdgeClick(e, link.id)}
/>
```

זה הדרך הכי פשוטה ונכונה!
