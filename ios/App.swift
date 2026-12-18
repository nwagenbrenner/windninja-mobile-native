import SwiftUI

struct Grid: Decodable {
    let cols, rows: Int
    let arrows: [[Double]]
}

@main struct WindNinja: App {
    var body: some Scene { WindowGroup { RunView() } }
}

struct RunView: View {
    @State private var server = "https://"
    @State private var token = ""
    struct Frame: Decodable { let id, valid: String }
    struct Batch: Decodable { let frames: [Frame] }
    @State private var first = 1
    @State private var last = 1
    @State private var results: [String:Grid] = [:]
    @State private var selected = ""
    @State private var message = "Server terrain • North up"
    @State private var busy = false

    var body: some View {
        NavigationStack {
            Form {
                Section("Connection") {
                    TextField("API URL", text: $server).textInputAutocapitalization(.never).autocorrectionDisabled()
                    SecureField("Access token", text: $token)
                }
                Section("HRRR • Momentum") {
                    Stepper("First hour +\(first)",value:$first,in:0...18)
                        .onChange(of:first) { _, n in last = max(n,last) }
                    Stepper("Last hour +\(last)",value:$last,in:first...18)
                    Button("Run WindNinja") { Task { await run() } }
                }.disabled(busy)
                Text(message)
                if let g = results[selected] {
                    Picker("Valid time",selection:$selected) {
                        ForEach(results.keys.sorted(),id: \.self) { Text($0).tag($0) }
                    }
                    Canvas { ctx, size in
                        let scale = min(size.width / Double(g.cols), size.height / Double(g.rows))
                        for a in g.arrows {
                            var c = ctx
                            c.translateBy(x:(a[0]+0.5)*scale,y:(a[1]+0.5)*scale)
                            c.rotate(by:.degrees(a[3]+180))
                            c.draw(Text("↑").foregroundColor(a[2]>=15 ? .orange : .teal),at:.zero)
                        }
                    }.frame(height:300)
                }
            }.navigationTitle("WindNinja Mobile")
        }
    }

    @MainActor func run() async {
        busy = true
        defer { busy = false }
        results = [:]; selected = ""
        do {
            guard let base = URL(string:server), base.scheme == "https" else { throw URLError(.badURL) }
            func request(_ path:String, body:Data? = nil) async throws -> Data {
                var r = URLRequest(url:base.appendingPathComponent(path))
                r.setValue("Bearer "+token,forHTTPHeaderField:"Authorization")
                if let body {
                    r.httpMethod = "POST"
                    r.httpBody = body
                    r.setValue("application/json",forHTTPHeaderField:"Content-Type")
                }
                let (data,response) = try await URLSession.shared.data(for:r)
                guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode)
                    else { throw URLError(.badServerResponse) }
                return data
            }
            let decoder = JSONDecoder()
            let payload = try JSONSerialization.data(withJSONObject:["first":first,"last":last])
            let batch = try decoder.decode(Batch.self,from:await request("runs",body:payload))
            for frame in batch.frames {
                let path = "runs/"+frame.id
                while true {
                    let state = try decoder.decode([String:String].self,from:await request(path))
                    let phase = state["status"] ?? "Unknown"
                    message = frame.valid+" • "+phase
                    if phase == "failed" { break }
                    if phase == "done" {
                        results[frame.valid] = try decoder.decode(Grid.self,from:await request(path+"/result"))
                        if selected.isEmpty { selected = frame.valid }
                        break
                    }
                    try await Task.sleep(for:.seconds(3))
                }
            }
            message = "\(results.count)/\(batch.frames.count) ready • Orange ≥15 mph"
        } catch { message = error.localizedDescription }
    }
}
