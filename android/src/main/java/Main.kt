package com.nwagenbrenner.windninja

import android.app.Activity
import android.os.Bundle
import android.graphics.*
import android.view.View
import android.widget.*
import java.net.URL
import javax.net.ssl.HttpsURLConnection
import org.json.JSONObject
import kotlin.concurrent.thread

class Main : Activity() {
    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        val form = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(32,32,32,32) }
        setContentView(ScrollView(this).apply { addView(form) })
        fun field(label:String,value:String):EditText {
            form.addView(TextView(this).apply { text=label })
            return EditText(this).apply { setSingleLine(); setText(value); form.addView(this) }
        }
        val server=field("API URL","https://")
        val token=field("Access token","").apply { inputType=129 }
        fun hour(label:String):Spinner {
            form.addView(TextView(this).apply { text=label })
            return Spinner(this).apply {
                adapter=ArrayAdapter(this@Main,android.R.layout.simple_spinner_dropdown_item,(0..18).map { "+$it h" })
                setSelection(1)
                form.addView(this)
            }
        }
        val first=hour("HRRR momentum • First hour")
        val last=hour("Last hour (inclusive)")
        val button=Button(this).apply { text="Run WindNinja"; form.addView(this) }
        val status=TextView(this).apply { text="Server terrain • North up"; form.addView(this) }
        var grid:JSONObject?=null
        val plot=object:View(this) {
            override fun onDraw(canvas:Canvas) {
                val g=grid ?: return
                val scale=width.toFloat()/maxOf(g.getInt("cols"),g.getInt("rows"))
                val arrows=g.getJSONArray("arrows")
                val paint=Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize=width/22f; textAlign=Paint.Align.CENTER }
                for(i in 0 until arrows.length()) {
                    val a=arrows.getJSONArray(i)
                    paint.color=if(a.getDouble(2)>=15) 0xffff8800.toInt() else 0xff008080.toInt()
                    canvas.save()
                    canvas.translate((a.getInt(0)+0.5f)*scale,(a.getInt(1)+0.5f)*scale)
                    canvas.rotate(a.getDouble(3).toFloat()+180f)
                    canvas.drawText("↑",0f,paint.textSize/3,paint)
                    canvas.restore()
                }
            }
        }
        form.addView(plot,-1,resources.displayMetrics.widthPixels)
        val results=linkedMapOf<String,JSONObject>()
        val times=Button(this).apply { text="Select valid time"; form.addView(this) }
        times.setOnClickListener {
            val labels=results.keys.toTypedArray()
            android.app.AlertDialog.Builder(this).setItems(labels) { _, i ->
                times.text=labels[i]
                grid=results[labels[i]]
                plot.invalidate()
            }.show()
        }
        button.setOnClickListener {
            val base=server.text.toString().trimEnd('/')+"/runs"
            val key=token.text.toString()
            if(first.selectedItemPosition>last.selectedItemPosition) {
                status.text="Last hour must be at or after first hour"
                return@setOnClickListener
            }
            val body=JSONObject().put("first",first.selectedItemPosition).put("last",last.selectedItemPosition)
            results.clear()
            times.text="Select valid time"
            button.isEnabled=false
            grid=null
            plot.invalidate()
            status.text="Submitting"
            thread {
                fun request(path:String,payload:JSONObject?=null):JSONObject {
                    val conn=URL(base+path).openConnection() as HttpsURLConnection
                    try {
                        conn.instanceFollowRedirects=false
                        conn.connectTimeout=15000
                        conn.readTimeout=30000
                        conn.setRequestProperty("Authorization","Bearer $key")
                        if(payload!=null) {
                            conn.doOutput=true
                            conn.setRequestProperty("Content-Type","application/json")
                            conn.outputStream.use { it.write(payload.toString().toByteArray()) }
                        }
                        return JSONObject(conn.inputStream.bufferedReader().use { it.readText() })
                    } finally { conn.disconnect() }
                }
                try {
                    val frames=request("",body).getJSONArray("frames")
                    for(i in 0 until frames.length()) {
                        val frame=frames.getJSONObject(i)
                        val path="/"+frame.getString("id")
                        val valid=frame.getString("valid")
                        while(true) {
                            if(isDestroyed) return@thread
                            val phase=request(path).getString("status")
                            runOnUiThread { status.text="$valid • $phase" }
                            if(phase=="failed") break
                            if(phase=="done") {
                                val result=request("$path/result")
                                runOnUiThread {
                                    results[valid]=result
                                    if(grid==null) {
                                        grid=result
                                        times.text=valid
                                        plot.invalidate()
                                    }
                                }
                                break
                            }
                            Thread.sleep(3000)
                        }
                    }
                    runOnUiThread { status.text="${results.size}/${frames.length()} ready • Orange ≥15 mph" }
                } catch(e:Exception) { runOnUiThread { status.text=e.message } }
                finally { runOnUiThread { button.isEnabled=true } }
            }
        }
    }
}
