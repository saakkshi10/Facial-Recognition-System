const video = document.getElementById('video');
const canvas = document.getElementById('canvas');
const startBtn = document.getElementById('start-btn');
const captureBtn = document.getElementById('capture-btn');
const statusText = document.getElementById('status-text');

let stream = null;

// Start Camera Stream
startBtn.addEventListener('click', async () => {
    try {
        if (!stream) {
            stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
            video.srcObject = stream;
            
            // Wait until video data is loaded
            video.onloadedmetadata = () => {
                video.play();
                startBtn.classList.replace('btn-primary', 'btn-warning');
                startBtn.innerHTML = '<i class="fa-solid fa-stop"></i> Stop Camera';
                captureBtn.disabled = false;
                $('#scanner-fx').fadeIn(); // Show cool scanning box
                statusText.innerText = 'Camera running. Align face with the box and press "Scan Face".';
            };
        } else {
            // Stop stream
            stream.getTracks().forEach(track => track.stop());
            video.srcObject = null;
            stream = null;
            startBtn.classList.replace('btn-warning', 'btn-primary');
            startBtn.innerHTML = '<i class="fa-solid fa-play"></i> Start Camera';
            captureBtn.disabled = true;
            $('#scanner-fx').fadeOut(); // Hide scanning box
            statusText.innerText = 'Camera stopped.';
        }
    } catch (err) {
        console.error("Error accessing camera:", err);
        alert("Unable to access camera. Please allow permissions.");
    }
});

// Capture frame and send
captureBtn.addEventListener('click', () => {
    if (!stream) return;
    
    // Set canvas dimensions
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    
    // Draw current frame on canvas
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    
    // Get Base64 image
    const dataURL = canvas.toDataURL('image/jpeg');
    
    submitImage(dataURL);
});

// File Upload Handler
function submitUpload() {
    const fileInput = document.getElementById('file-upload');
    if (!fileInput.files || fileInput.files.length === 0) return;
    
    const file = fileInput.files[0];
    const reader = new FileReader();
    
    reader.onload = function(e) {
        // e.target.result contains base64 representation of image
        submitImage(e.target.result);
    };
    reader.readAsDataURL(file);
}

// Send Ajax Request to Backend
function submitImage(base64Image) {
    showLoading();
    
    $.ajax({
        url: '/api/recognize',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ image: base64Image }),
        success: function(response) {
            displayResult(response);
        },
        error: function(err) {
            console.error("Server Error:", err);
            showError("Error processing request. Check server logs.");
        }
    });
}

function showLoading() {
    $('#result-card').show();
    $('#match-details').hide();
    $('#no-match-details').hide();
    $('#initial-placeholder').hide();
    $('#video-overlay').css('display', 'flex'); // Show video overlay loader
    
    $('#result-header').removeClass('bg-success bg-danger').addClass('bg-secondary');
    $('#result-header').html('<i class="fa-solid fa-spinner fa-spin me-2"></i> Analyzing Matrix...');
}

function showError(msg) {
    $('#video-overlay').hide();
    $('#initial-placeholder').hide();
    $('#match-details').hide();
    $('#no-match-details').show();
    
    $('#status-icon').removeClass('fa-user-shield').addClass('fa-triangle-exclamation').css('color', '#dc3545');
    $('#no-match-msg').text(msg);
    
    $('#result-header').removeClass('bg-success bg-secondary').addClass('bg-danger');
    $('#result-header').html('<i class="fa-solid fa-circle-xmark me-2"></i> Integrity Error');
}

function displayResult(res) {
    $('#video-overlay').hide();
    $('#initial-placeholder').hide();
    
    if (res.status === 'success' && res.match) {
        // Found match!
        $('#result-header').removeClass('bg-secondary bg-danger').addClass('bg-success');
        $('#result-header').html('<i class="fa-solid fa-check-circle me-2"></i> Target Confirmed');
        $('#result-card').removeClass('match-fail').addClass('match-success');
        
        let criminal = res.criminal;
        
        $('#criminal-name').text(`${criminal.first_name} ${criminal.last_name}`);
        $('#criminal-alias').text(criminal.alias || 'Unknown');
        $('#criminal-dob').text(criminal.dob || 'Unknown');
        $('#criminal-blood').text(criminal.blood_group || 'Unknown');
        $('#criminal-gender').text(criminal.gender || 'Unknown');
        $('#criminal-danger').text(criminal.danger_level);
        $('#criminal-crimes').text(criminal.crime_details || '');
        
        // Dynamically style danger level
        $('#criminal-danger').removeClass('text-danger text-warning text-success text-dark');
        if(criminal.danger_level === 'High' || criminal.danger_level === 'Extreme') $('#criminal-danger').addClass('text-danger');
        else if(criminal.danger_level === 'Medium') $('#criminal-danger').addClass('text-warning text-dark');
        else $('#criminal-danger').addClass('text-success');
        
        // Load image
        if (criminal.image_path) {
            $('#criminal-img').attr('src', '/' + criminal.image_path);
        } else {
            $('#criminal-img').attr('src', 'https://via.placeholder.com/150');
        }
        
        // Confidence UI Update
        let pct = res.confidence_percentage;
        $('#confidence-text').text(`${pct}%`);
        $('#confidence-bar').css('width', `${pct}%`).attr('aria-valuenow', pct);
        
        if (pct < 50) $('#confidence-bar').removeClass('bg-success bg-primary').addClass('bg-warning');
        else $('#confidence-bar').removeClass('bg-warning bg-primary').addClass('bg-success');

        $('#no-match-details').hide();
        $('#match-details').removeClass('d-none').show(); // Force show

    } else {
        // No match
        $('#result-header').removeClass('bg-success bg-secondary').addClass('bg-danger');
        $('#result-card').removeClass('match-success').addClass('match-fail');
        $('#result-header').html('<i class="fa-solid fa-times-circle me-2"></i> Object Not Found');
        
        $('#status-icon').removeClass('fa-triangle-exclamation').addClass('fa-user-shield').css('color', '#6c757d');
        $('#no-match-msg').text(res.message || 'No matching records tracked.');
        
        $('#match-details').hide();
        $('#no-match-details').show();
    }
}
