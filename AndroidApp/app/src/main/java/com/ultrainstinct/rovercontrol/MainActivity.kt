package com.ultrainstinct.rovercontrol

import android.annotation.SuppressLint
import android.app.AlertDialog
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothSocket
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.view.MotionEvent
import android.widget.Button
import android.widget.TextView
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import java.io.IOException
import java.io.OutputStream
import java.util.UUID
import java.util.concurrent.Executors

// Talks to Bluetooth_Control.py on the rover: a single ASCII character per
// command (F/B/L/R/S) sent over a Bluetooth Classic (RFCOMM/SPP) socket.
class MainActivity : AppCompatActivity() {

    private val sppUuid: UUID = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")
    private val executor = Executors.newSingleThreadExecutor()

    private var bluetoothSocket: BluetoothSocket? = null
    private var outputStream: OutputStream? = null

    private lateinit var statusText: TextView
    private lateinit var directionButtons: List<Button>

    private val requestPermissionLauncher =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
            if (granted) pickDevice() else toast("Bluetooth permission is required to connect")
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        statusText = findViewById(R.id.statusText)

        val forwardButton = findViewById<Button>(R.id.forwardButton)
        val backwardButton = findViewById<Button>(R.id.backwardButton)
        val leftButton = findViewById<Button>(R.id.leftButton)
        val rightButton = findViewById<Button>(R.id.rightButton)
        val stopButton = findViewById<Button>(R.id.stopButton)

        directionButtons = listOf(forwardButton, backwardButton, leftButton, rightButton, stopButton)

        // Press-and-hold: send the direction while the button is held down,
        // stop the moment it's released so the rover never drives blind
        setHoldToDrive(forwardButton, 'F')
        setHoldToDrive(backwardButton, 'B')
        setHoldToDrive(leftButton, 'L')
        setHoldToDrive(rightButton, 'R')

        stopButton.setOnClickListener { sendCommand('S') }

        findViewById<Button>(R.id.connectButton).setOnClickListener { requestPermissionAndPickDevice() }
    }

    private fun setHoldToDrive(button: Button, command: Char) {
        button.setOnTouchListener { _, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> sendCommand(command)
                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> sendCommand('S')
            }
            false
        }
    }

    private fun requestPermissionAndPickDevice() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S ||
            ContextCompat.checkSelfPermission(this, android.Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED
        ) {
            pickDevice()
        } else {
            requestPermissionLauncher.launch(android.Manifest.permission.BLUETOOTH_CONNECT)
        }
    }

    @SuppressLint("MissingPermission")
    private fun pickDevice() {
        val adapter = (getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter
        if (adapter == null || !adapter.isEnabled) {
            toast("Enable Bluetooth and pair with the rover first")
            return
        }

        val bondedDevices = adapter.bondedDevices.toList()
        if (bondedDevices.isEmpty()) {
            toast("No paired devices found. Pair with the rover in Android Bluetooth settings first")
            return
        }

        val names = bondedDevices.map { it.name ?: it.address }.toTypedArray()
        AlertDialog.Builder(this)
            .setTitle("Select the rover")
            .setItems(names) { _, index -> connectTo(bondedDevices[index]) }
            .show()
    }

    @SuppressLint("MissingPermission")
    private fun connectTo(device: BluetoothDevice) {
        statusText.text = getString(R.string.status_connecting)
        executor.execute {
            try {
                val socket = device.createRfcommSocketToServiceRecord(sppUuid)
                socket.connect()
                bluetoothSocket = socket
                outputStream = socket.outputStream

                runOnUiThread {
                    statusText.text = getString(R.string.status_connected, device.name ?: device.address)
                    directionButtons.forEach { it.isEnabled = true }
                }
            } catch (e: IOException) {
                runOnUiThread {
                    statusText.text = getString(R.string.status_disconnected)
                    toast("Could not connect: ${e.message}")
                }
            }
        }
    }

    private fun sendCommand(command: Char) {
        val stream = outputStream ?: return
        executor.execute {
            try {
                stream.write(command.code)
            } catch (e: IOException) {
                runOnUiThread {
                    statusText.text = getString(R.string.status_disconnected)
                    directionButtons.forEach { it.isEnabled = false }
                    toast("Connection lost")
                }
            }
        }
    }

    private fun toast(message: String) = Toast.makeText(this, message, Toast.LENGTH_SHORT).show()

    override fun onDestroy() {
        super.onDestroy()
        sendCommand('S')
        try {
            bluetoothSocket?.close()
        } catch (e: IOException) {
            // socket already closed
        }
        executor.shutdown()
    }
}
